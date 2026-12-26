/* SPDX-License-Identifier: LGPL-2.1-or-later */
/*
 * libcamera's real exposure, black level, white balance and gamma code (class IPASoftSimple) in front of a
 * calculated sensor. Used by test-exposure. One line per frame: what the picture shows of a grey wall, 0 to 255.
 *   exposure-sim SENSOR GAIN_MIN GAIN_MAX GAIN_DEFAULT CODE1 EXP_MAX EXP_LATE,GAIN_LATE,EARLIER LIGHT FRAMES TUNING BLACK
 * EXP_LATE, GAIN_LATE: how many pictures after its calculation a value acts. libcamera 0.4.0 takes 3 for granted
 * EARLIER: in so many of 100 pictures it is one less, as with a varying load.
 * CODE1: gain code for 1x. The gain is code / CODE1, or 1 + code / CODE1 if GAIN_MIN is 0 (hi1336)
 */
#include <algorithm>
#include <cmath>
#include <deque>
#include <iostream>
#include <linux/v4l2-controls.h>
#include <random>
#include <string.h>
#include <sys/mman.h>
#include <unistd.h>

#include <libcamera/base/shared_fd.h>
#include <libcamera/base/unique_fd.h>
#include <libcamera/controls.h>
#include <libcamera/ipa/soft_ipa_interface.h>

#include "libcamera/internal/software_isp/debayer_params.h"
#include "libcamera/internal/software_isp/swisp_stats.h"

using namespace libcamera;
extern "C" IPAInterface *ipaCreate();

struct Set { int exposure, gain; };

int main(int argc, char **argv)
{
	if (argc != 12)
		return 2;
	const std::string model = argv[1];
	const int gmin = atoi(argv[2]), gmax = atoi(argv[3]), gdef = atoi(argv[4]), one = atoi(argv[5]), emax = atoi(argv[6]);
	int el, gl, early;
	if (sscanf(argv[7], "%d,%d,%d", &el, &gl, &early) != 3)
		return 2;
	const double light = atof(argv[8]), black = atof(argv[11]);
	const int frames = atoi(argv[9]);

	auto map = [](size_t n, SharedFD &fd) {
		UniqueFD u(memfd_create("x", 0));
		if (ftruncate(u.get(), n)) exit(2);
		void *p = mmap(nullptr, n, PROT_READ | PROT_WRITE, MAP_SHARED, u.get(), 0);
		fd = SharedFD(std::move(u));
		return p;
	};
	SharedFD fs, fp;
	auto *stats = static_cast<SwIspStats *>(map(sizeof(SwIspStats), fs));
	auto *params = static_cast<DebayerParams *>(map(sizeof(DebayerParams), fp));

	ControlId ide(V4L2_CID_EXPOSURE, "Exposure", "v4l2", ControlTypeInteger32, {}), idg(V4L2_CID_ANALOGUE_GAIN, "Gain", "v4l2", ControlTypeInteger32, {});
	ControlIdMap idmap{ { V4L2_CID_EXPOSURE, &ide }, { V4L2_CID_ANALOGUE_GAIN, &idg } };
	ControlInfoMap::Map m;
	m[&ide] = ControlInfo(8, emax, emax / 2);
	m[&idg] = ControlInfo(gmin, gmax, gdef);
	ControlInfoMap info(std::move(m), idmap);

	auto *ipa = static_cast<ipa::soft::IPASoftInterface *>(ipaCreate());
	ControlInfoMap out;
	int ret = ipa->init(IPASettings{ argv[10], model }, fs, fp, info, &out);
	if (ret) { std::cerr << "init " << ret << "\n"; return 2; }
	ipa::soft::IPAConfigInfo cfg;
	cfg.sensorControls = info;
	ret = ipa->configure(cfg);
	if (ret) { std::cerr << "configure " << ret << "\n"; return 2; }

	/* As SimpleCameraData: written at once and noted for the frame in which it is expected to act (the largest delay is 2) */
	std::deque<Set> note{ { emax / 2, gdef } }, wrote(6, Set{ emax / 2, gdef });
	Set next = note[0];
	ipa->setSensorControls.connect(ipa, [&](const ControlList &c) {
		next = { c.get(V4L2_CID_EXPOSURE).get<int32_t>(), c.get(V4L2_CID_ANALOGUE_GAIN).get<int32_t>() };
	});
	ipa->start();

	/* A room: 4000 surfaces from dark to bright, a few lamps. Warm light: red, green, blue as the bare sensor sees them */
	std::mt19937 rnd(1), jitter(2);
	std::vector<double> room;
	std::lognormal_distribution<double> d(std::log(0.18), 0.9);
	for (int i = 0; i < 4000; i++) room.push_back(i % 100 < 3 ? 4.0 : std::min(d(rnd), 1.0));
	const double col[3] = { 0.62, 1.0, 0.48 };
	std::normal_distribution<double> noise(0, 1.0);

	for (int f = 0; f < frames; f++) {
		/* What acts in this frame. The driver keeps every value inside its limits */
		int j = int(jitter() % 100) < early;
		int e = std::clamp(wrote[wrote.size() - el + j].exposure, 8, emax) & ~1;
		int g = std::clamp(wrote[wrote.size() - gl + j].gain, gmin, gmax);
		double full = light * e / 4096.0 * (gmin ? g / double(one) : 1 + g / double(one));
		auto pixel = [&](double s, int c) { return std::clamp(int(std::lround((black + s * full * 1023 * col[c] + noise(rnd)))), 0, 1023) >> 2; };
		SwIspStats s{};
		for (double x : room) {
			unsigned r = pixel(x, 0), gr = pixel(x, 1), b = pixel(x, 2);
			s.sumR_ += r; s.sumG_ += gr; s.sumB_ += b;
			s.yHistogram[(r * 77 + gr * 150 + b * 29) * SwIspStats::kYHistogramSize / (256 * 256)]++;
		}
		ipa->queueRequest(f, ControlList());
		ipa->computeParams(f);
		/* Grey wall, 18 %. White: share of the picture that is at the end of the scale */
		int white = 0;
		for (double x : room) white += params->green[pixel(x, 1)] >= 250;
		std::cout << f << " " << int(params->red[pixel(0.18, 0)]) << " " << int(params->green[pixel(0.18, 1)]) << " " << int(params->blue[pixel(0.18, 2)]) << " " << white * 100 / room.size() << " " << e << " " << g << " " << next.gain;
		/* Greys of 2, 5, 40 and 70 %, each red, green, blue: do they stay grey? Without noise */
		auto still = [&](double s, int c) { return std::clamp(int(std::lround(black + s * full * 1023 * col[c])), 0, 1023) >> 2; };
		for (double x : { 0.02, 0.05, 0.4, 0.7 })
			std::cout << " " << int(params->red[still(x, 0)]) << " " << int(params->green[still(x, 1)]) << " " << int(params->blue[still(x, 2)]);
		std::cout << "\n";
		*stats = s;
		ControlList sensor(info);
		const Set &n = note[std::max(0, int(note.size()) - 3)];
		sensor.set(V4L2_CID_EXPOSURE, n.exposure);
		sensor.set(V4L2_CID_ANALOGUE_GAIN, n.gain);
		ipa->processStats(f, 0, sensor);
		note.push_back(next);
		wrote.push_back(next);
	}
	ipa->stop();
	return 0;
}
