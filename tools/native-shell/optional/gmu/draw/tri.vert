#version 450
// SPDX-License-Identifier: GPL-2.0-only
// Edge at x + y = 256.5 pixels, so no pixel centre lies on it.
void main() { gl_Position = vec4(gl_VertexIndex == 1 ? 256.5 / 128.0 - 1.0 : -1.0, gl_VertexIndex == 2 ? 256.5 / 128.0 - 1.0 : -1.0, 0.0, 1.0); }
