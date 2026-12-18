/* SPDX-License-Identifier: GPL-2.0-only */
#include <assert.h>
#include <stdbool.h>
#include <stdint.h>
#include <stddef.h>
#include <stdio.h>
#include <string.h>
#include <errno.h>
typedef uint8_t u8; typedef uint16_t u16; typedef uint32_t u32; typedef unsigned long long u64;
#define BIT(n) (1UL << (n))
#define READ_ONCE(x) (x)
#define IS_ERR_OR_NULL(x) (!(x))
#define container_of(p,t,m) ((t *)((char *)(p) - offsetof(t,m)))
#define fallthrough __attribute__((fallthrough))
#define min(a,b) ((a)<(b)?(a):(b))
#ifdef TRACE
#define dev_dbg(d,...) printf(__VA_ARGS__)
#else
#define dev_dbg(d,...) do { if (0) printf(__VA_ARGS__); } while (0)
#endif
#define dev_err(d,...) ((void)0)
#define dev_err_once dev_err
#define dev_warn_ratelimited dev_err
#define mutex_lock(x) ((void)0)
#define mutex_unlock(x) ((void)0)
#define spin_lock_irqsave(l,f) ((f)=0)
#define spin_unlock_irqrestore(l,f) ((void)(f))
#define HZ 100
#define msecs_to_jiffies(x) (x)
struct work_struct { bool pending; };
static bool schedule_work(struct work_struct *w) { bool new=!w->pending; w->pending=true; return new; }
#define queue_work(q,w) schedule_work(w)
struct completion { bool done; };
static void complete(struct completion *c) { c->done=true; }
static void reinit_completion(struct completion *c) { c->done=false; }
static bool completion_done(struct completion *c) { return c->done; }
static bool wait_for_completion_timeout(struct completion *c, unsigned timeout) { return c->done; }
static bool test_and_set_bit(unsigned n, unsigned long *f) { bool old=!!(*f & BIT(n)); *f|=BIT(n); return old; }
static bool test_and_clear_bit(unsigned n, unsigned long *f) { bool old=!!(*f & BIT(n)); *f&=~BIT(n); return old; }
#define clear_bit(n,f) ((void)test_and_clear_bit(n,f))
#define UCSI_CCI_BUSY BIT(28)
#define UCSI_CCI_ACK_COMPLETE BIT(29)
#define UCSI_CCI_COMMAND_COMPLETE BIT(31)
#define UCSI_CCI_CONNECTOR(c) (((c)&0xfe)>>1)
#define ACK_PENDING 0
#define COMMAND_PENDING 1
#define EVENT_PENDING 2
#define UCSI_ENABLE_NTFY_CONNECTOR_CHANGE BIT(14)
#define UCSI_ACK_CC_CI 4
#define UCSI_ACK_COMMAND_COMPLETE BIT(17)
#define UCSI_ACK_CONNECTOR_CHANGE BIT(16)
#define UCSI_GET_CONNECTOR_STATUS 0x12
#define UCSI_CONNECTOR_NUMBER(n) ((u64)(n)<<16)
#define UCSI_MAX_DATA_LENGTH(u) 256
#define UCSI_CCI 4
#define UCSI_SET_UOR 9
#define UCSI_SET_UOR_ROLE(r) ((u64)(r)<<23)
#define UCSI_SET_UOR_ACCEPT_ROLE_SWAPS BIT(25)
#define UCSI_SWAP_TIMEOUT_MS 5000
#define UCSI_VERSION_2_0 0x200
#define UCSI_VERSION_2_1 0x210
#define UCSI_VERSION_3_0 0x300
#define UCSI_CONSTAT_CONNECT_CHANGE BIT(14)
#define UCSI_CONSTAT_PARTNER_CHANGE BIT(11)
#define UCSI_CONSTAT_POWER_DIR_CHANGE BIT(12)
#define UCSI_CONSTAT_POWER_OPMODE_CHANGE BIT(2)
#define UCSI_CONSTAT_POWER_LEVEL_CHANGE BIT(6)
#define UCSI_CONSTAT_CAM_CHANGE BIT(8)
#define UCSI_CONSTAT_BC_CHANGE BIT(9)
#define UCSI_CONSTAT_SINK_PATH_CHANGE BIT(13)
#define UCSI_CONSTAT_PARTNER_TYPE_DFP 1
#define UCSI_CONSTAT_PARTNER_TYPE_UFP 2
#define UCSI_CONSTAT_PARTNER_TYPE_CABLE 3
#define UCSI_CONSTAT_PARTNER_TYPE_CABLE_AND_UFP 4
#define UCSI_CONSTAT_PARTNER_TYPE_DEBUG 5
#define UCSI_CONSTAT_PARTNER_TYPE_AUDIO 6
#define UCSI_CONSTAT_PWR_OPMODE_PD 3
#define UCSI_USB4_IMPLIES_USB BIT(2)
#define UCSI_CAP_GET_PD_MESSAGE BIT(1)
#define UCSI_CAP_CABLE_DETAILS BIT(2)
#define UCSI_CONSTAT_CURR_SCALE_MULT 5
#define UCSI_CONSTAT_VOLT_SCALE_MULT 5
#define UCSI_CONSTAT(c,f) ((c)->status.f)
enum typec_data_role { TYPEC_DEVICE, TYPEC_HOST };
enum typec_role { TYPEC_SINK, TYPEC_SOURCE };
enum usb_role { USB_ROLE_NONE, USB_ROLE_HOST, USB_ROLE_DEVICE };
#define TYPEC_MODE_DEBUG 1
#define TYPEC_MODE_AUDIO 2
#define TYPEC_STATE_USB 3
#define USB_MODE_USB4 4
#define DWC3_GCTL_PRTCAP_HOST 1
#define DWC3_GCTL_PRTCAP_DEVICE 2
#define USB_DR_MODE_OTG 3
#define USB_DR_MODE_HOST 1
#define USB_DR_MODE_PERIPHERAL 2
struct dwc3 { void *dev; int lock, dr_mode, role_switch_default_mode; u32 desired_dr_role; struct work_struct drd_work; };
struct usb_role_switch { struct dwc3 *dwc; };
static struct dwc3 *usb_role_switch_get_drvdata(struct usb_role_switch *s) { return s->dwc; }
static void dwc3_pre_set_role(struct dwc3 *d, enum usb_role role) { }
static int dwc3_usb_role_switch_set(struct usb_role_switch *s, enum usb_role role);
struct ucsi; struct ucsi_connector;
struct typec_port { struct ucsi_connector *con; enum typec_data_role data; enum typec_role power; int orientation; };
struct ucsi_operations { int (*sync_control)(struct ucsi *,u64,u32*,void*,size_t,void*,size_t); void (*connector_status)(struct ucsi_connector *); };
struct ucsi { void *dev, *driver_data; unsigned long flags; u64 ntfy; unsigned version, quirks; struct { unsigned num_connectors, features; } cap; struct ucsi_connector *connector; struct completion complete; struct ucsi_operations *ops; };
struct status { unsigned CONNECTED, CHANGE, PARTNER_TYPE, PARTNER_FLAG_USB, PARTNER_FLAGS, PWR_DIR, PWR_OPMODE, PARTNER_FLAG_USB4_GEN4, PARTNER_FLAG_USB4_GEN3, PWR_READING_READY_V2_1, CURRENT_SCALE_V2_1, VOLTAGE_SCALE_V2_1, PEAK_CURRENT_V2_1, AVG_CURRENT_V2_1, VBUS_VOLTAGE_V2_1; };
struct ucsi_connector { struct ucsi *ucsi; struct status status; struct work_struct work; struct typec_port *port; void *partner; struct usb_role_switch *usb_role_sw; struct completion complete; unsigned num, lock, peak_current, avg_current, vbus_voltage; };
struct pmic_glink_hdr { u32 owner,type,opcode; };
#define __force
typedef u32 __le32;
struct __attribute__((packed)) ucsi_notify_ind_msg { struct pmic_glink_hdr hdr; u32 notification, receiver, reserved; };
struct gpio_desc { int level; };
#define PMIC_GLINK_MAX_PORTS 3
#define TYPEC_ORIENTATION_NONE 0
#define TYPEC_ORIENTATION_NORMAL 1
#define TYPEC_ORIENTATION_REVERSE 2
struct pmic_glink_ucsi { void *dev; struct gpio_desc *port_orientation[3]; struct ucsi *ucsi; struct work_struct notify_work; };
#define UC_UCSI_READ_BUF_REQ 0x11
#define UC_UCSI_WRITE_BUF_REQ 0x12
#define UC_UCSI_USBC_NOTIFY_IND 0x13
#define le32_to_cpu(x) (x)
static u32 firmware_cci; static struct status firmware_status; static int fail_read, fail_status, fail_ack, role_error; static unsigned notifications, role_calls, ack_calls, orientation_calls, swap_calls; static int dp_connected;
static int pmic_glink_ucsi_read(struct ucsi *u,unsigned off,void *data,size_t len) { assert(off==UCSI_CCI && len==sizeof(u32)); if(fail_read) return -EIO; memcpy(data,&firmware_cci,len); return 0; }
static void pmic_glink_ucsi_read_ack(struct pmic_glink_ucsi *u,const void *d,int n) { }
static void pmic_glink_ucsi_write_ack(struct pmic_glink_ucsi *u,const void *d,int n) { }
static void ucsi_connector_change(struct ucsi *,u8);
static int ucsi_acknowledge(struct ucsi *,bool);
static int ucsi_send_command_common(struct ucsi *u,u64 cmd,void *out,size_t n,void *msg,size_t m,bool ack) { if(fail_status) return -EIO; memcpy(out,&firmware_status,n); int ret=ucsi_acknowledge(u,ack); return ret?: (int)n; }
static int fake_sync(struct ucsi *u,u64 cmd,u32 *c,void *d,size_t n,void *m,size_t s) { ack_calls++; assert(cmd & UCSI_ACK_COMMAND_COMPLETE); return fail_ack?-EIO:0; }
static void *ucsi_get_drvdata(struct ucsi *u) { return u->driver_data; }
static int gpiod_get_value(struct gpio_desc *g) { return g->level; }
static int typec_set_orientation(struct typec_port *p,int orientation) { p->orientation=orientation; orientation_calls++; return 0; }
static void typec_set_data_role(struct typec_port *p,enum typec_data_role r) { p->data=r; }
static void typec_set_pwr_role(struct typec_port *p,enum typec_role r) { p->power=r; }
static void typec_set_mode(struct typec_port *p,int mode) { }
static void typec_partner_set_usb_mode(void *p,int mode) { }
static int usb_role_switch_set_role(struct usb_role_switch *s,enum usb_role r) { role_calls++; return role_error?:dwc3_usb_role_switch_set(s,r); }
static int ucsi_register_partner(struct ucsi_connector *c) { c->partner=c; return 0; }
static void ucsi_unregister_partner(struct ucsi_connector *c) { c->partner=NULL; }
static void ucsi_pwr_opmode_change(struct ucsi_connector *c) { }
static void ucsi_port_psy_changed(struct ucsi_connector *c) { }
static void ucsi_orientation(struct ucsi_connector *c) { }
static void ucsi_altmode_update_active(struct ucsi_connector *c) { }
static void trace_ucsi_connector_change(int num,struct ucsi_connector *c) { }
static int ucsi_check_connection(struct ucsi_connector *c);
static int ucsi_get_partner_identity(struct ucsi_connector *c) { return 0; }
static int ucsi_check_cable(struct ucsi_connector *c) { return 0; }
static int ucsi_register_partner_pdos(struct ucsi_connector *c) { return 0; }
static int ucsi_check_connector_capability(struct ucsi_connector *c) { return 0; }
static int ucsi_check_altmodes(struct ucsi_connector *c) { return 0; }
static int ucsi_partner_task(struct ucsi_connector *c,int(*fn)(struct ucsi_connector*),int retries,unsigned delay) { return 0; }
static struct ucsi_connector *typec_get_drvdata(struct typec_port *p) { return p->con; }
static int ucsi_role_cmd(struct ucsi_connector *c,u64 cmd) { swap_calls++; return 0; }
