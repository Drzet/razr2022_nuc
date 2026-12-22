// SPDX-License-Identifier: GPL-2.0-only
/*
 * One small Vulkan draw into memory, checked pixel by pixel on the CPU.
 * No window, no desktop. Proves which device rendered: the kernel's own GPU
 * cycle counter for this process must rise on hardware.
 *
 *   oneli-draw                 list devices, draw on Turnip, fail if there is none
 *   oneli-draw --software      control: the same draw on llvmpipe
 *   oneli-draw --frames N      repeat, N up to 600, about 30 per second
 *
 * gcc -O2 -o oneli-draw oneli-draw.c      needs vulkan/vulkan.h, loads libvulkan.so.1
 */
#define VK_NO_PROTOTYPES
#include <dirent.h>
#include <dlfcn.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
#include <unistd.h>
#include <vulkan/vulkan.h>
#include "shaders.h"

#define N 256
#define FNS(X) X(CreateInstance) X(EnumeratePhysicalDevices) X(GetPhysicalDeviceProperties2) \
	X(GetPhysicalDeviceQueueFamilyProperties) X(GetPhysicalDeviceMemoryProperties) X(CreateDevice) X(GetDeviceQueue) \
	X(CreateImage) X(GetImageMemoryRequirements) X(AllocateMemory) X(BindImageMemory) X(CreateImageView) X(CreateBuffer) \
	X(GetBufferMemoryRequirements) X(BindBufferMemory) X(MapMemory) X(InvalidateMappedMemoryRanges) X(CreateRenderPass) \
	X(CreateFramebuffer) X(CreateShaderModule) X(CreatePipelineLayout) X(CreateGraphicsPipelines) X(CreateCommandPool) \
	X(AllocateCommandBuffers) X(BeginCommandBuffer) X(EndCommandBuffer) X(CmdBeginRenderPass) X(CmdEndRenderPass) \
	X(CmdBindPipeline) X(CmdPushConstants) X(CmdDraw) X(CmdCopyImageToBuffer) X(CmdPipelineBarrier) X(CreateFence) \
	X(ResetFences) X(WaitForFences) X(QueueSubmit) X(DeviceWaitIdle)
#define X(f) static PFN_vk##f vk##f;
FNS(X)
#undef X
static PFN_vkGetInstanceProcAddr gipa;

#define OK(c) do { VkResult r_ = (c); if (r_ != VK_SUCCESS) { \
	printf("FAIL %s: %d%s\n", #c, r_, r_ == VK_ERROR_DEVICE_LOST ? " (device lost)" : r_ == VK_TIMEOUT ? " (timeout)" : ""); exit(1); } } while (0)

/* GPU cycles and time the msm driver has booked for this process */
static bool usage(uint64_t *cycles, uint64_t *ns)
{
	DIR *d = opendir("/proc/self/fdinfo");
	struct dirent *e;
	bool found = false;

	*cycles = *ns = 0;
	while (d && (e = readdir(d))) {
		char p[300], l[256];
		uint64_t c = 0, t = 0, v;
		bool msm = false;
		FILE *f;

		snprintf(p, sizeof(p), "/proc/self/fdinfo/%s", e->d_name);
		f = fopen(p, "r");
		while (f && fgets(l, sizeof(l), f)) {
			if (!strncmp(l, "drm-driver:", 11) && strstr(l, "msm"))
				msm = true;
			if (sscanf(l, "drm-cycles-gpu: %lu", &v) == 1)
				c = v;
			if (sscanf(l, "drm-engine-gpu: %lu", &v) == 1)
				t = v;
		}
		if (f)
			fclose(f);
		found |= msm;
		/* the same client can appear on more than one descriptor */
		if (msm && c > *cycles)
			*cycles = c, *ns = t;
	}
	if (d)
		closedir(d);
	return found;
}

static uint32_t memtype(VkPhysicalDevice pd, uint32_t bits, VkMemoryPropertyFlags want)
{
	VkPhysicalDeviceMemoryProperties m;

	vkGetPhysicalDeviceMemoryProperties(pd, &m);
	for (uint32_t i = 0; i < m.memoryTypeCount; i++)
		if ((bits >> i & 1) && (m.memoryTypes[i].propertyFlags & want) == want)
			return i;
	printf("FAIL no memory type 0x%x\n", want);
	exit(1);
}

static VkShaderModule shader(VkDevice d, const uint32_t *w, size_t n)
{
	VkShaderModuleCreateInfo i = { VK_STRUCTURE_TYPE_SHADER_MODULE_CREATE_INFO, .codeSize = n, .pCode = w };
	VkShaderModule m;

	OK(vkCreateShaderModule(d, &i, NULL, &m));
	return m;
}

int main(int argc, char **argv)
{
	bool soft = false;
	int frames = 1;

	for (int i = 1; i < argc; i++) {
		if (!strcmp(argv[i], "--software"))
			soft = true;
		else if (!strcmp(argv[i], "--frames") && i + 1 < argc)
			frames = atoi(argv[++i]);
		else
			frames = 0;
	}
	if (frames < 1 || frames > 600) {
		fprintf(stderr, "usage: oneli-draw [--software] [--frames 1..600]\n");
		return 2;
	}
	setvbuf(stdout, NULL, _IOLBF, 0);

	void *lib = dlopen("libvulkan.so.1", RTLD_NOW);
	if (!lib || !(gipa = (PFN_vkGetInstanceProcAddr)dlsym(lib, "vkGetInstanceProcAddr"))) {
		printf("FAIL no Vulkan loader (package libvulkan1)\n");
		return 1;
	}
	VkInstance in = NULL;
#define X(f) if (strcmp(#f, "CreateInstance") == 0 || in) vk##f = (PFN_vk##f)gipa(in, "vk" #f);
	FNS(X)
	VkApplicationInfo app = { VK_STRUCTURE_TYPE_APPLICATION_INFO, .pApplicationName = "oneli-draw", .apiVersion = VK_API_VERSION_1_2 };
	VkInstanceCreateInfo ii = { VK_STRUCTURE_TYPE_INSTANCE_CREATE_INFO, .pApplicationInfo = &app };
	OK(vkCreateInstance(&ii, NULL, &in));
	FNS(X)
#undef X

	VkPhysicalDevice pds[8], pd = NULL;
	uint32_t n = 8;
	VkResult er = vkEnumeratePhysicalDevices(in, &n, pds);
	if (er != VK_SUCCESS && er != VK_INCOMPLETE)
		OK(er);
	for (uint32_t i = 0; i < n; i++) {
		VkPhysicalDeviceDriverProperties dr = { VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_DRIVER_PROPERTIES };
		VkPhysicalDeviceProperties2 p = { VK_STRUCTURE_TYPE_PHYSICAL_DEVICE_PROPERTIES_2, &dr };

		vkGetPhysicalDeviceProperties2(pds[i], &p);
		bool hit = soft ? dr.driverID == VK_DRIVER_ID_MESA_LLVMPIPE : dr.driverID == VK_DRIVER_ID_MESA_TURNIP;
		printf("%c %s, %s %s, vendor 0x%x device 0x%x\n", hit && !pd ? '*' : ' ', p.properties.deviceName, dr.driverName,
		       dr.driverInfo, p.properties.vendorID, p.properties.deviceID);
		if (hit && !pd)
			pd = pds[i];
	}
	if (!pd) {
		printf("FAIL no %s device\n", soft ? "llvmpipe" : "Turnip");
		return 1;
	}

	uint32_t qf = 0, qn = 8;
	VkQueueFamilyProperties qp[8];
	vkGetPhysicalDeviceQueueFamilyProperties(pd, &qn, qp);
	while (qf < qn && !(qp[qf].queueFlags & VK_QUEUE_GRAPHICS_BIT))
		qf++;
	if (qf == qn) {
		printf("FAIL no graphics queue\n");
		return 1;
	}
	float prio = 0.5f;
	VkDeviceQueueCreateInfo qi = { VK_STRUCTURE_TYPE_DEVICE_QUEUE_CREATE_INFO, .queueFamilyIndex = qf, .queueCount = 1, .pQueuePriorities = &prio };
	VkDeviceCreateInfo di = { VK_STRUCTURE_TYPE_DEVICE_CREATE_INFO, .queueCreateInfoCount = 1, .pQueueCreateInfos = &qi };
	VkDevice d;
	VkQueue q;
	OK(vkCreateDevice(pd, &di, NULL, &d));
	vkGetDeviceQueue(d, qf, 0, &q);

	const VkFormat fmt = VK_FORMAT_R8G8B8A8_UINT;
	VkImageCreateInfo imi = { VK_STRUCTURE_TYPE_IMAGE_CREATE_INFO, .imageType = VK_IMAGE_TYPE_2D, .format = fmt, .extent = { N, N, 1 },
		.mipLevels = 1, .arrayLayers = 1, .samples = 1, .usage = VK_IMAGE_USAGE_COLOR_ATTACHMENT_BIT | VK_IMAGE_USAGE_TRANSFER_SRC_BIT };
	VkImage im;
	VkMemoryRequirements mr;
	VkDeviceMemory mem, bm;
	OK(vkCreateImage(d, &imi, NULL, &im));
	vkGetImageMemoryRequirements(d, im, &mr);
	VkMemoryAllocateInfo ai = { VK_STRUCTURE_TYPE_MEMORY_ALLOCATE_INFO, .allocationSize = mr.size,
		.memoryTypeIndex = memtype(pd, mr.memoryTypeBits, VK_MEMORY_PROPERTY_DEVICE_LOCAL_BIT) };
	OK(vkAllocateMemory(d, &ai, NULL, &mem));
	OK(vkBindImageMemory(d, im, mem, 0));
	VkImageViewCreateInfo vi = { VK_STRUCTURE_TYPE_IMAGE_VIEW_CREATE_INFO, .image = im, .viewType = VK_IMAGE_VIEW_TYPE_2D, .format = fmt,
		.subresourceRange = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 1, 0, 1 } };
	VkImageView iv;
	OK(vkCreateImageView(d, &vi, NULL, &iv));

	VkBufferCreateInfo bi = { VK_STRUCTURE_TYPE_BUFFER_CREATE_INFO, .size = N * N * 4, .usage = VK_BUFFER_USAGE_TRANSFER_DST_BIT };
	VkBuffer buf;
	uint8_t *px;
	OK(vkCreateBuffer(d, &bi, NULL, &buf));
	vkGetBufferMemoryRequirements(d, buf, &mr);
	ai.allocationSize = mr.size;
	ai.memoryTypeIndex = memtype(pd, mr.memoryTypeBits, VK_MEMORY_PROPERTY_HOST_VISIBLE_BIT);
	OK(vkAllocateMemory(d, &ai, NULL, &bm));
	OK(vkBindBufferMemory(d, buf, bm, 0));
	OK(vkMapMemory(d, bm, 0, VK_WHOLE_SIZE, 0, (void **)&px));

	VkAttachmentDescription at = { .format = fmt, .samples = 1, .loadOp = VK_ATTACHMENT_LOAD_OP_CLEAR, .storeOp = VK_ATTACHMENT_STORE_OP_STORE,
		.stencilLoadOp = VK_ATTACHMENT_LOAD_OP_DONT_CARE, .stencilStoreOp = VK_ATTACHMENT_STORE_OP_DONT_CARE,
		.finalLayout = VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL };
	VkAttachmentReference ref = { 0, VK_IMAGE_LAYOUT_COLOR_ATTACHMENT_OPTIMAL };
	VkSubpassDescription sp = { .colorAttachmentCount = 1, .pColorAttachments = &ref };
	VkSubpassDependency dep = { 0, VK_SUBPASS_EXTERNAL, VK_PIPELINE_STAGE_COLOR_ATTACHMENT_OUTPUT_BIT, VK_PIPELINE_STAGE_TRANSFER_BIT,
		VK_ACCESS_COLOR_ATTACHMENT_WRITE_BIT, VK_ACCESS_TRANSFER_READ_BIT, 0 };
	VkRenderPassCreateInfo ri = { VK_STRUCTURE_TYPE_RENDER_PASS_CREATE_INFO, .attachmentCount = 1, .pAttachments = &at, .subpassCount = 1,
		.pSubpasses = &sp, .dependencyCount = 1, .pDependencies = &dep };
	VkRenderPass rp;
	OK(vkCreateRenderPass(d, &ri, NULL, &rp));
	VkFramebufferCreateInfo fi = { VK_STRUCTURE_TYPE_FRAMEBUFFER_CREATE_INFO, .renderPass = rp, .attachmentCount = 1, .pAttachments = &iv,
		.width = N, .height = N, .layers = 1 };
	VkFramebuffer fb;
	OK(vkCreateFramebuffer(d, &fi, NULL, &fb));

	VkPushConstantRange pr = { VK_SHADER_STAGE_FRAGMENT_BIT, 0, 4 };
	VkPipelineLayoutCreateInfo li = { VK_STRUCTURE_TYPE_PIPELINE_LAYOUT_CREATE_INFO, .pushConstantRangeCount = 1, .pPushConstantRanges = &pr };
	VkPipelineLayout pl;
	OK(vkCreatePipelineLayout(d, &li, NULL, &pl));
	VkPipelineShaderStageCreateInfo st[2] = {
		{ VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_VERTEX_BIT, .module = shader(d, vert_spv, sizeof(vert_spv)), .pName = "main" },
		{ VK_STRUCTURE_TYPE_PIPELINE_SHADER_STAGE_CREATE_INFO, .stage = VK_SHADER_STAGE_FRAGMENT_BIT, .module = shader(d, frag_spv, sizeof(frag_spv)), .pName = "main" } };
	VkPipelineVertexInputStateCreateInfo vs = { VK_STRUCTURE_TYPE_PIPELINE_VERTEX_INPUT_STATE_CREATE_INFO };
	VkPipelineInputAssemblyStateCreateInfo ia = { VK_STRUCTURE_TYPE_PIPELINE_INPUT_ASSEMBLY_STATE_CREATE_INFO, .topology = VK_PRIMITIVE_TOPOLOGY_TRIANGLE_LIST };
	VkViewport vp = { 0, 0, N, N, 0, 1 };
	VkRect2D sc = { { 0, 0 }, { N, N } };
	VkPipelineViewportStateCreateInfo vps = { VK_STRUCTURE_TYPE_PIPELINE_VIEWPORT_STATE_CREATE_INFO, .viewportCount = 1, .pViewports = &vp, .scissorCount = 1, .pScissors = &sc };
	VkPipelineRasterizationStateCreateInfo rs = { VK_STRUCTURE_TYPE_PIPELINE_RASTERIZATION_STATE_CREATE_INFO, .lineWidth = 1 };
	VkPipelineMultisampleStateCreateInfo ms = { VK_STRUCTURE_TYPE_PIPELINE_MULTISAMPLE_STATE_CREATE_INFO, .rasterizationSamples = 1 };
	VkPipelineColorBlendAttachmentState ba = { .colorWriteMask = 15 };
	VkPipelineColorBlendStateCreateInfo cb = { VK_STRUCTURE_TYPE_PIPELINE_COLOR_BLEND_STATE_CREATE_INFO, .attachmentCount = 1, .pAttachments = &ba };
	VkGraphicsPipelineCreateInfo gi = { VK_STRUCTURE_TYPE_GRAPHICS_PIPELINE_CREATE_INFO, .stageCount = 2, .pStages = st, .pVertexInputState = &vs,
		.pInputAssemblyState = &ia, .pViewportState = &vps, .pRasterizationState = &rs, .pMultisampleState = &ms, .pColorBlendState = &cb,
		.layout = pl, .renderPass = rp };
	VkPipeline pipe;
	OK(vkCreateGraphicsPipelines(d, VK_NULL_HANDLE, 1, &gi, NULL, &pipe));

	VkCommandPoolCreateInfo ci = { VK_STRUCTURE_TYPE_COMMAND_POOL_CREATE_INFO, .flags = VK_COMMAND_POOL_CREATE_RESET_COMMAND_BUFFER_BIT, .queueFamilyIndex = qf };
	VkCommandPool cp;
	OK(vkCreateCommandPool(d, &ci, NULL, &cp));
	VkCommandBufferAllocateInfo ca = { VK_STRUCTURE_TYPE_COMMAND_BUFFER_ALLOCATE_INFO, .commandPool = cp, .commandBufferCount = 1 };
	VkCommandBuffer c;
	OK(vkAllocateCommandBuffers(d, &ca, &c));
	VkFenceCreateInfo fci = { VK_STRUCTURE_TYPE_FENCE_CREATE_INFO };
	VkFence fence;
	OK(vkCreateFence(d, &fci, NULL, &fence));

	uint64_t c0, t0, c1, t1, slow = 0;
	bool msm = usage(&c0, &t0);
	for (uint32_t k = 0; k < (uint32_t)frames; k++) {
		VkCommandBufferBeginInfo cbi = { VK_STRUCTURE_TYPE_COMMAND_BUFFER_BEGIN_INFO };
		VkClearValue cl = { .color.uint32 = { 1, 2, 3, 4 } };
		VkRenderPassBeginInfo rb = { VK_STRUCTURE_TYPE_RENDER_PASS_BEGIN_INFO, .renderPass = rp, .framebuffer = fb, .renderArea = sc, .clearValueCount = 1, .pClearValues = &cl };
		VkBufferImageCopy cpy = { .imageSubresource = { VK_IMAGE_ASPECT_COLOR_BIT, 0, 0, 1 }, .imageExtent = { N, N, 1 } };
		VkBufferMemoryBarrier hb = { VK_STRUCTURE_TYPE_BUFFER_MEMORY_BARRIER, .srcAccessMask = VK_ACCESS_TRANSFER_WRITE_BIT, .dstAccessMask = VK_ACCESS_HOST_READ_BIT,
			.srcQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED, .dstQueueFamilyIndex = VK_QUEUE_FAMILY_IGNORED, .buffer = buf, .size = VK_WHOLE_SIZE };
		VkSubmitInfo si = { VK_STRUCTURE_TYPE_SUBMIT_INFO, .commandBufferCount = 1, .pCommandBuffers = &c };
		VkMappedMemoryRange rg = { VK_STRUCTURE_TYPE_MAPPED_MEMORY_RANGE, .memory = bm, .size = VK_WHOLE_SIZE };
		struct timespec a, b;

		memset(px, 0xee, N * N * 4);
		OK(vkBeginCommandBuffer(c, &cbi));
		vkCmdBeginRenderPass(c, &rb, VK_SUBPASS_CONTENTS_INLINE);
		vkCmdBindPipeline(c, VK_PIPELINE_BIND_POINT_GRAPHICS, pipe);
		vkCmdPushConstants(c, pl, VK_SHADER_STAGE_FRAGMENT_BIT, 0, 4, &k);
		vkCmdDraw(c, 3, 1, 0, 0);
		vkCmdEndRenderPass(c);
		vkCmdCopyImageToBuffer(c, im, VK_IMAGE_LAYOUT_TRANSFER_SRC_OPTIMAL, buf, 1, &cpy);
		vkCmdPipelineBarrier(c, VK_PIPELINE_STAGE_TRANSFER_BIT, VK_PIPELINE_STAGE_HOST_BIT, 0, 0, NULL, 1, &hb, 0, NULL);
		OK(vkEndCommandBuffer(c));
		clock_gettime(CLOCK_MONOTONIC, &a);
		OK(vkQueueSubmit(q, 1, &si, fence));
		OK(vkWaitForFences(d, 1, &fence, VK_TRUE, 10000000000ull));
		clock_gettime(CLOCK_MONOTONIC, &b);
		OK(vkResetFences(d, 1, &fence));
		OK(vkInvalidateMappedMemoryRanges(d, 1, &rg));
		uint64_t ms = (b.tv_sec - a.tv_sec) * 1000 + (b.tv_nsec - a.tv_nsec) / 1000000;
		if (ms > slow)
			slow = ms;
		for (uint32_t y = 0; y < N; y++)
			for (uint32_t x = 0; x < N; x++) {
				uint8_t in_[4] = { x, y, x * y + k, 255 }, out[4] = { 1, 2, 3, 4 };

				if (memcmp(px + (y * N + x) * 4, x + y < N ? in_ : out, 4)) {
					uint8_t *g = px + (y * N + x) * 4;

					printf("FAIL frame %u pixel %u,%u is %u %u %u %u\n", k, x, y, g[0], g[1], g[2], g[3]);
					return 1;
				}
			}
		if (frames > 1)
			usleep(33000);
	}
	OK(vkDeviceWaitIdle(d));
	/* the driver books a job just after it signals it done */
	for (int i = 0; i < 20; i++) {
		msm = usage(&c1, &t1) || msm;
		if (!msm || c1 > c0)
			break;
		usleep(10000);
	}
	printf("%d frame%s, every pixel right, slowest %lu ms\n", frames, frames > 1 ? "s" : "", slow);
	if (msm)
		printf("GPU time of this process: %lu cycles, %lu us\n", c1 - c0, (t1 - t0) / 1000);
	else
		printf("GPU time of this process: none, no msm device open\n");
	if (!soft && c1 <= c0) {
		printf("FAIL the kernel booked no GPU cycles for this draw\n");
		return 1;
	}
	/* one-shot process: exit frees the Vulkan objects */
	printf("PASS %s\n", soft ? "software control" : "hardware draw");
	return 0;
}
