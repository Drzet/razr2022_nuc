/* SPDX-License-Identifier: GPL-2.0-only */
/* Exact retained indicator build; fixture identity is deliberately NOT approved
 * for real transport. No runtime override, command-line input or shell. */
#define DESCRIPTOR_RELEASE "7.3.0-rc6-uartdiag-g839fbb81db10"
#define DESCRIPTOR_LAB_APPROVED 0
#define DESC_VID "0xffff"
#define DESC_PID "0xfffe"
#define DESC_PRODUCT "ONELI_NATIVE_INDICATOR_FIXTURE_V1"
#define DESC_MARKER "N1_INDICATOR_DESCRIPTOR_FIXTURE_V1"
#define DESC_CFG "/oneli-descriptor-cfg"
#define DESC_MODULES "/oneli-descriptor-modules"
#define DESC_OF "/sys/firmware/devicetree/base/soc@0/usb@a600000"
static const struct module_pin {
    const char *name;
    size_t bytes;
    const char *sha;
} descriptor_modules[]={
    {"libcomposite.ko",90752,"b2a85c1a7319988b049a515942ed6f2435dd0f934634b1bdcb2b507576d1d47b"},
    {"u_serial.ko",25496,"c1d2347d748eeebd2cca31ecba760540b639cc73505703b8eb86aa8422e300da"},
    {"usb_f_acm.ko",16520,"b007a7f25a345a238cb0e631c6a5e95a6813b5ca1183c2c8dd5e7f00244bff16"}
};
enum { DESC_SEND_MS=20000, DESC_CLEAN_MS=38000 };
enum desc_action {
    CHECK_UDC, CHECK_MODULES, LOAD_COMPOSITE, LOAD_SERIAL, LOAD_ACM,
    MAKE_MOUNTPOINT, MOUNT_CONFIG, CHECK_EMPTY, MAKE_GADGET,
    SET_VID, SET_PID, SET_USB, SET_DEVICE, SET_CLASS, SET_SUBCLASS, SET_PROTOCOL,
    MAKE_STRINGS, SET_PRODUCT, MAKE_CONFIG, SET_POWER, SET_ATTRS,
    MAKE_FUNCTION, LINK_FUNCTION, RECHECK_UDC, BIND_UDC, CHECK_BIND,
    OBSERVE_UNTIL, UNBIND_UDC, UNLINK_FUNCTION, REMOVE_FUNCTION, REMOVE_CONFIG,
    REMOVE_STRINGS, REMOVE_GADGET, UNMOUNT_CONFIG, REMOVE_MOUNTPOINT, DESC_ACTIONS
};
static const char *const desc_actions[] __attribute__((unused))={
    "check-udc","check-modules","load-libcomposite","load-u_serial","load-usb_f_acm",
    "make-mountpoint","mount-configfs","check-empty","make-gadget","vid","pid",
    "bcdUSB","bcdDevice","class","subclass","protocol","make-strings","product",
    "make-config","power","attributes","make-acm","link-acm","recheck-udc","bind",
    "readback","observe-until","unbind","unlink-acm","remove-acm","remove-config",
    "remove-strings","remove-gadget","unmount","remove-mountpoint"
};
/* Model and real backend share this exact finite transition sequence. A
 * returned failure does not authorize another bind, unload, or retry. Each
 * backend tracks ownership; cleanup of uncertain binding fails closed. */
struct desc_ops {
    bool (*step)(void *,enum desc_action,int64_t);
    int64_t (*clock)(void *);
};
static bool desc_budget(const struct desc_ops *ops,void *ctx,int64_t start,int limit)
{
    int64_t t=ops->clock(ctx);
    return t>=start&&t<start+limit;
}
static void descriptor_cycle(const struct desc_ops *ops,void *ctx,int64_t start)
{
    for(enum desc_action a=CHECK_UDC;a<=OBSERVE_UNTIL;a=(enum desc_action)(a+1)){
        if(!desc_budget(ops,ctx,start,DESC_SEND_MS)||!ops->step(ctx,a,start))
            break;
    }
    for(enum desc_action a=UNBIND_UDC;a<DESC_ACTIONS;a=(enum desc_action)(a+1)){
        if(!desc_budget(ops,ctx,start,DESC_CLEAN_MS)||!ops->step(ctx,a,start))
            break;
    }
}
