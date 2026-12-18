static struct dwc3 dwc;
static struct usb_role_switch sw;
static struct ucsi_operations ops = { .sync_control=fake_sync, .connector_status=pmic_glink_ucsi_connector_status };
static struct gpio_desc gpio;
static struct ucsi u;
static struct ucsi_connector con;
static struct typec_port port;
static struct pmic_glink_ucsi gl;
static void reset(void) {
    dwc=(struct dwc3){.dr_mode=USB_DR_MODE_OTG,.role_switch_default_mode=USB_DR_MODE_PERIPHERAL};
    sw=(struct usb_role_switch){.dwc=&dwc};
    u=(struct ucsi){.ntfy=UCSI_ENABLE_NTFY_CONNECTOR_CHANGE,.version=0x120,.driver_data=&gl,.cap={.num_connectors=1},.connector=&con,.ops=&ops};
    con=(struct ucsi_connector){.ucsi=&u,.num=1,.port=&port,.usb_role_sw=&sw};
    port=(struct typec_port){.con=&con}; gpio.level=0; gl=(struct pmic_glink_ucsi){.ucsi=&u,.port_orientation={&gpio}};
    fail_read=fail_status=fail_ack=role_error=0; notifications=role_calls=ack_calls=orientation_calls=swap_calls=0; dp_connected=0;
    firmware_cci=2;
}
static void status(unsigned attached,unsigned partner,unsigned change) { firmware_status=(struct status){.CONNECTED=attached,.PARTNER_TYPE=partner,.PARTNER_FLAG_USB=attached,.PARTNER_FLAGS=attached,.CHANGE=change,.PWR_DIR=TYPEC_SINK}; }
static void rx_raw(u32 cci) { struct ucsi_notify_ind_msg msg={.hdr={.opcode=UC_UCSI_USBC_NOTIFY_IND},.notification=cci}; pmic_glink_ucsi_callback(&msg,sizeof(msg),&gl); notifications++; }
static void rx(void) { rx_raw(firmware_cci); }
static void drain(void) {
    if (gl.notify_work.pending) { gl.notify_work.pending=false; pmic_glink_ucsi_notify(&gl.notify_work); }
    if (con.work.pending) { con.work.pending=false; ucsi_handle_connector_change(&con.work); }
    dwc.drd_work.pending=false;
}
static void attach(unsigned p) { status(1,p,UCSI_CONSTAT_CONNECT_CHANGE); rx(); drain(); }
static void detach(void) { status(0,0,UCSI_CONSTAT_CONNECT_CHANGE); rx(); drain(); }
int main(void) {
    reset();
    for(unsigned i=0;i<4;i++) { gpio.level=i%2; dp_connected=1; attach(UCSI_CONSTAT_PARTNER_TYPE_UFP); assert(port.orientation==(i%2?TYPEC_ORIENTATION_REVERSE:TYPEC_ORIENTATION_NORMAL)); assert(con.partner && port.data==TYPEC_HOST && port.power==TYPEC_SINK && dwc.desired_dr_role==DWC3_GCTL_PRTCAP_HOST); dp_connected=0; detach(); assert(!con.partner && port.orientation==TYPEC_ORIENTATION_NONE && dwc.desired_dr_role==DWC3_GCTL_PRTCAP_DEVICE); attach(UCSI_CONSTAT_PARTNER_TYPE_DFP); assert(con.partner && port.data==TYPEC_DEVICE && dwc.desired_dr_role==DWC3_GCTL_PRTCAP_DEVICE); detach(); }
    assert(role_calls==16 && ack_calls==16 && orientation_calls==16);
    puts("PASS four dock-PC-dock cycles, host/sink and USB-only device fallback");
    reset(); status(1,UCSI_CONSTAT_PARTNER_TYPE_UFP,UCSI_CONSTAT_CONNECT_CHANGE); rx(); rx(); assert(gl.notify_work.pending); drain(); assert(con.partner && role_calls==1 && notifications==2); puts("PASS coalesced GLINK notify");
    reset(); firmware_cci=2; ucsi_notify_common(&u,firmware_cci); assert(con.work.pending); ucsi_notify_common(&u,firmware_cci); status(1,UCSI_CONSTAT_PARTNER_TYPE_UFP,UCSI_CONSTAT_CONNECT_CHANGE); drain(); assert(con.partner && role_calls==1); puts("PASS duplicate connector event while pending");
    reset(); attach(UCSI_CONSTAT_PARTNER_TYPE_DFP); detach(); dp_connected=1; status(1,UCSI_CONSTAT_PARTNER_TYPE_UFP,UCSI_CONSTAT_CONNECT_CHANGE); drain(); assert(!con.partner && dwc.desired_dr_role==DWC3_GCTL_PRTCAP_DEVICE && dp_connected); assert(ucsi_dr_swap(&port,TYPEC_HOST)==-ENOTCONN && !swap_calls); rx(); drain(); assert(con.partner && dwc.desired_dr_role==DWC3_GCTL_PRTCAP_HOST && dp_connected); puts("PASS missing notification reproduces local no-partner; late notify recovers in fixture");
    reset(); status(1,UCSI_CONSTAT_PARTNER_TYPE_UFP,UCSI_CONSTAT_CONNECT_CHANGE); firmware_cci=UCSI_CCI_BUSY|2; rx(); drain(); assert(!con.partner && !role_calls); firmware_cci=2; rx(); drain(); assert(con.partner); puts("PASS BUSY CCI no premature connector work; later valid CCI");
    reset(); fail_status=1; attach(UCSI_CONSTAT_PARTNER_TYPE_UFP); assert(!con.partner && !(u.flags&BIT(EVENT_PENDING))); fail_status=0; fail_ack=1; rx(); drain(); assert(!con.partner && !(u.flags&BIT(EVENT_PENDING))); fail_ack=0; rx(); drain(); assert(con.partner); puts("PASS status and ACK failure then later notification");
    reset(); role_error=-EIO; attach(UCSI_CONSTAT_PARTNER_TYPE_UFP); assert(con.partner && port.data==TYPEC_HOST && dwc.desired_dr_role==0); role_error=0; status(1,UCSI_CONSTAT_PARTNER_TYPE_UFP,UCSI_CONSTAT_PARTNER_CHANGE); rx(); drain(); assert(dwc.desired_dr_role==DWC3_GCTL_PRTCAP_HOST); puts("PASS role failure distinct from partner absence");
    reset(); attach(UCSI_CONSTAT_PARTNER_TYPE_DFP); status(0,0,UCSI_CONSTAT_CONNECT_CHANGE); assert(!ucsi_check_connection(&con) && !con.partner); attach(UCSI_CONSTAT_PARTNER_TYPE_UFP); assert(con.partner && port.power==TYPEC_SINK); puts("PASS delayed connection check detach and subsequent attach");
    reset(); u.ntfy=0; status(1,UCSI_CONSTAT_PARTNER_TYPE_DFP,UCSI_CONSTAT_CONNECT_CHANGE); rx(); drain(); assert(!con.partner); u.ntfy=UCSI_ENABLE_NTFY_CONNECTOR_CHANGE; rx(); drain(); assert(con.partner); gpio.level=-EIO; detach(); assert(port.orientation==TYPEC_ORIENTATION_NONE); gpio.level=1; attach(UCSI_CONSTAT_PARTNER_TYPE_DFP); assert(port.orientation==TYPEC_ORIENTATION_REVERSE); puts("PASS early notification, initial device detach/reattach, reverse orientation");
    reset(); fail_read=1; status(1,UCSI_CONSTAT_PARTNER_TYPE_UFP,UCSI_CONSTAT_CONNECT_CHANGE); rx(); drain(); assert(!con.partner && !role_calls); fail_read=0; rx(); drain(); assert(con.partner); puts("PASS failed CCI read then later notify");
    reset(); firmware_cci=0; status(1,UCSI_CONSTAT_PARTNER_TYPE_UFP,UCSI_CONSTAT_CONNECT_CHANGE); rx_raw(2); drain(); assert(!con.partner && !role_calls); firmware_cci=2; rx(); drain(); assert(con.partner); puts("PASS raw connector CCI versus deferred zero CCI distinguishes loss");
    reset(); status(1,UCSI_CONSTAT_PARTNER_TYPE_DFP,UCSI_CONSTAT_CONNECT_CHANGE); struct pmic_glink_hdr short_msg={.opcode=UC_UCSI_USBC_NOTIFY_IND}; pmic_glink_ucsi_callback(&short_msg,sizeof(short_msg),&gl); drain(); assert(con.partner); puts("PASS header-only notification preserves existing handling without reading payload");
    return 0;
}
