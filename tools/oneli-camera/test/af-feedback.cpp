// SPDX-License-Identifier: LGPL-2.1-or-later
#include "oneli_focus.h"
#include <cassert>
#include <string>
#include <iostream>
using libcamera::OneliFocus;

static void checkReason(const std::string &expected, double score, double light)
{
	OneliFocus af;
	af.start("ov50a", 767);
	int rejects = 0;
	bool second = false;
	for (int i = 0; i < 250; ++i) {
		bool initial = i < 18;
		double value = initial ? (expected == "flat" ? 0 : 1) : score;
		if (expected == "peak-lost" && af.position() == 511 && !second)
			value = 5;
		af.publish({value, initial || rejects ? 100 : light});
		if (af.advance() == 639)
			second = true;
		if (af.reason()) {
			assert(expected == af.reason() && af.rejected().light == light);
			assert(af.position() == 767 && af.returned());
			++rejects;
		}
	}
	assert(rejects == 1 && af.tracking());
}

int main()
{
	checkReason("dark", 1, 10);
	checkReason("bright", 1, 250);
	checkReason("exposure-drift", 1, 135);
	checkReason("flat", 0, 100);
	checkReason("no-gain", 1, 100);
	checkReason("peak-lost", 1, 100);
	OneliFocus af;
	af.start("ov50a", 767);
	int moves = 0;
	for (int i = 0; i < 180; ++i) {
		// Flat start, transient exposure change, peak at the last coarse point.
		af.publish({af.position() == 959 ? 2.0 : 0.0, i >= 18 && i < 28 ? 150.0 : 100.0});
		moves += af.advance() != 0;
		assert(!af.reason());
	}
	assert(af.tracking() && af.position() == 959 && moves == 6);
	for (int i = 0; i < 180; ++i) {
		af.publish({i / 3 % 2 ? 0.5 : 4.0, 100});
		assert(!af.advance());
	}
	for (int i = 0; i < 6; ++i) {
		af.publish({2, 100});
		assert(!af.advance());
	}
	for (int i = 0; i < 12; ++i) {
		af.publish({0, 100});
		assert(af.advance() == (i == 11 ? 383 : 0));
	}
	std::cout << "AF rejection reasons, transient light, flat samples and tracking passed\n";
}
