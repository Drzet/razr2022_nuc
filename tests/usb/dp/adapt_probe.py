#!/usr/bin/env python3
"""Adapt disposable prior PS5169 probe harness for int GPIO setter."""
import pathlib,sys
p=pathlib.Path(sys.argv[1])
s=p.read_text()
def change(old,new):
 global s
 assert s.count(old)==1,old
 s=s.replace(old,new)
change("static int raw_reads, source_oneli = 1;","static int raw_reads, source_oneli = 1;\nstatic int fail_gpio_high, fail_gpio_low;")
change("    source_oneli = 1;\n}","    fail_gpio_high = fail_gpio_low = 0;\n    source_oneli = 1;\n}")
change("static void gpiod_set_value_cansleep(struct gpio_desc *gpio, int v)\n{ assert(gpio); gpio->last=v; if (v) gpio_high++; else gpio_low++; }","static int gpiod_set_value_cansleep(struct gpio_desc *gpio, int v)\n{ assert(gpio); if(v){gpio_high++;if(fail_gpio_high)return -ETIMEDOUT;}else{gpio_low++;if(fail_gpio_low)return -EREMOTEIO;}gpio->last=v;return 0; }")
marker='    puts("PS5169 production lifecycle fault injection PASS (host mocks, not kernel/hardware)");'
change(marker,r'''    reset_fake();
    client.data = NULL;
    fail_gpio_high = 1;
    assert(ps5169_probe(&client) == -ETIMEDOUT);
    assert(!powered && !raw_reads && !io_writes && !sleep_10ms && !sw_registered && !rt_registered && gpio_low == 1);
    assert_clean(NO_FAULT);
    reset_fake();
    client.data = NULL;
    fail_gpio_high = fail_gpio_low = 1;
    assert(ps5169_probe(&client) == -ETIMEDOUT);
    assert(!powered && !raw_reads && !io_writes && gpio_low == 1);
    reset_fake();
    client.data = NULL;
    assert(ps5169_probe(&client) == 0);
    ps5169_remove(&client);
    assert(!powered && !fake_enable.last);
    assert(switch_gets == switch_puts && mux_gets == mux_puts);
    assert(sw_registered == sw_unregistered && rt_registered == rt_unregistered);
    puts("PASS enable GPIO failure, cleanup failure, primary errno and reprobe");
'''+marker)
p.write_text(s)
