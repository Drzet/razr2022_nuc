#version 450
// SPDX-License-Identifier: GPL-2.0-only
layout(push_constant) uniform P { uint seed; };
layout(location = 0) out uvec4 c;
void main() { uvec2 p = uvec2(gl_FragCoord.xy); c = uvec4(p.x, p.y, (p.x * p.y + seed) & 255u, 255u); }
