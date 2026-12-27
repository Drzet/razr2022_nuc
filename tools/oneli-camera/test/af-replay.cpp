// SPDX-License-Identifier: LGPL-2.1-or-later
// Replay centre scores measured on the owner's handset, 27 December.
// Pass the directory containing oneli_focus.h to the compiler with -I.
#include "oneli_focus.h"
#include <cassert>
#include <cstdio>
#include <iostream>
#include <map>
#include <vector>

using libcamera::OneliFocus;
using Curve = std::map<int, double>;

static const Curve mainNear = {
	{383,2.91}, {447,3.01}, {511,3.24}, {575,3.52}, {639,3.91},
	{703,4.54}, {767,5.50}, {831,6.89}, {895,7.23}, {959,6.28}
};
static const Curve mainFar = {
	{383,7.99}, {447,11.47}, {511,13.95}, {575,13.02}, {639,9.70},
	{703,6.26}, {767,3.75}, {831,2.42}, {895,1.82}, {959,1.54}, {1023,1.43}
};
static const Curve wide = {
	{415,2.70}, {431,2.89}, {447,2.98}, {463,3.30}, {479,3.21},
	{495,2.91}, {511,2.68}, {527,2.55}, {543,2.47}
};
static const Curve wideReturn = {
	{415,2.54}, {431,2.72}, {447,2.97}, {463,3.28}, {479,3.22},
	{495,2.92}, {511,2.67}, {527,2.55}, {543,2.46}
};

static int replay(OneliFocus &af, const Curve &curve, int expected, double light)
{
	int command = af.position(), previous = command, age = 8;
	int moves = 0, last = 0;
	for (int i = 1; i <= 360; ++i) {
		int at = age++ < 8 ? previous : command;
		af.publish({ curve.at(at), light });
		int move = af.advance();
		assert(!af.advance()); // never consume a result twice
		if (move) {
			++moves;
			last = i;
			previous = command;
			command = move;
			age = 0;
		}
	}
	std::cout << "position " << command << ", moves " << moves << ", final move " << last << '\n';
	assert(af.tracking() && !af.returned() && command == expected && moves <= 9 && last <= 160);
	return moves;
}

int main(int argc, char **argv)
{
	OneliFocus af;
	af.start("ov32c4c", 767);
	assert(!af.enabled());
	af.start("hi1336", 511);
	assert(!af.enabled());
	af.start("ov50a", 767);
	assert(af.enabled());
	assert(replay(af, mainNear, 895, 125));
	assert(replay(af, mainFar, 511, 116));
	assert(!replay(af, mainFar, 511, 116));
	af.stop();
	assert(!af.enabled());
	for (auto curve : { &wide, &wideReturn }) {
		af.start("hi1336", 447);
		assert(replay(af, *curve, 463, 146));
	}
	af.start("ov50a", 767);
	for (int i = 0; i < 180; ++i) {
		af.publish({ 1, i < 90 ? 12.0 : 240.0 });
		assert(!af.advance());
	}
	for (int i = 0; i < 180; ++i) {
		af.publish({ 1, 125 });
		af.advance();
	}
	assert(af.tracking() && af.returned() && af.position() == 767);
	// Lose contrast on return to the measured peak. Keep the old position.
	af.start("ov50a", 767);
	int visits = 0;
	for (int i = 0; i < 200; ++i) {
		af.publish({visits >= 2 ? 1.0 : mainNear.at(af.position()), 125});
		if (af.advance() == 895)
			++visits;
	}
	assert(visits >= 2 && af.returned() && af.position() == 767);
	af.failed();
	for (int i = 0; i < 100; ++i) {
		af.publish({ 2, 100 });
		assert(!af.advance());
	}
	for (unsigned step : { 3, 4 }) {
		unsigned stride = 97 * step + 5;
		std::vector<uint8_t> pixels(stride * 77, 127);
		auto v = OneliFocus::measure(pixels.data(), pixels.size(), 97, 77, stride, step);
		assert(v.score == 0 && v.light == 127);
		assert(!OneliFocus::measure(pixels.data(), pixels.size()-1, 97, 77, stride, step).light);
		assert(!OneliFocus::measure(pixels.data(), pixels.size(), 97, 77, 50, step).light);
	}
	if (argc > 1) {
		std::vector<uint8_t> pixels(1920 * 1080 * 3);
		for (int i = 1; i < argc; i++) {
			FILE *f = fopen(argv[i], "rb");
			assert(f && fread(pixels.data(), 1, pixels.size(), f) == pixels.size());
			fclose(f);
			auto v = OneliFocus::measure(pixels.data(), pixels.size(), 1920, 1080, 5760, 3);
			std::cout << "sampled green score " << v.score << " mean " << v.light << '\n';
		}
	}
}
