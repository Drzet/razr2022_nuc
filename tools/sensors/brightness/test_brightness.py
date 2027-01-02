# SPDX-License-Identifier: GPL-2.0-only
"""Replay measured #70 values and input transitions without a desktop."""
import unittest
from unittest.mock import patch
import brightness as b


class TestBrightness(unittest.TestCase):
    def test_measured_light(self):
        for level,leak in b.WHITE+[(3515,624),(1758,140),(3515,529),(3515,104)]:
            low,high = b.bounds(125+leak,level)
            self.assertLessEqual(low,125)
            self.assertGreaterEqual(high,125)

    def test_no_feedback(self):
        for lux in (0,5,20,32,125,500,2000,10000):
            level=b.curve(lux)
            c=b.Control()
            for t in range(20):
                added=(t%2)*b.interp(b.WHITE,level)
                self.assertIsNone(c.target(t,level,lux+added))

    def test_lagged_app_switch(self):
        c=b.Control()
        self.assertIsNone(c.target(0,1407,90))
        self.assertIsNone(c.target(6,1407,125))

    def test_curve(self):
        levels=[b.curve(i) for i in range(10001)]
        self.assertEqual(levels,sorted(levels))
        self.assertEqual(len(set(levels[20:126])),106)
        self.assertEqual([b.curve(x) for x in (0,32,10000,50000)],[352,1404,3515,3515])

    def test_room(self):
        for raw in (40.5,102.5,125):
            c=b.Control()
            self.assertIsNone(c.target(0,1407,raw))
            self.assertIsNone(c.target(1,1407,raw))
        c=b.Control()
        self.assertIsNone(c.target(0,1407,220.8))
        self.assertEqual(c.target(1,1407,220.8),1791)

    def test_recover_from_407(self):
        c=b.Control()
        self.assertIsNone(c.target(0,407,40.5))
        self.assertEqual(c.target(1,407,40.5),1299)

    def test_one_second_full_range(self):
        for start,raw,goal in ((352,11000,3515),(3514,11000,3515),(3515,0,352)):
            c=b.Control()
            self.assertIsNone(c.target(0,start,raw))
            self.assertIsNone(c.target(.999,start,raw))
            self.assertEqual(c.target(1,start,raw),goal)

    def test_reversal(self):
        c=b.Control()
        self.assertIsNone(c.target(0,1407,11000))
        self.assertIsNone(c.target(.9,1407,0))
        self.assertIsNone(c.target(1,1407,0))
        self.assertEqual(c.target(2,1407,0),352)

    def test_uncertain_direction(self):
        c=b.Control()
        for t in (0,1,2):
            self.assertIsNone(c.target(t,1407,102.5))

    def replay(self, events, times, levels, on=True):
        writes=[]
        with patch.object(b,"read_events",return_value=iter(events)), patch.object(
                b.time,"monotonic",side_effect=[0,*times]), patch.object(
                b,"power",return_value=on), patch.object(b,"current",side_effect=levels), patch.object(
                b,"setlevel",side_effect=writes.append):
            result=b.listen(None,703)
        return result,writes

    def test_quiet_bright(self):
        self.assertEqual(self.replay([5000,None],[0,1,1],[703]*3)[1],[3255])

    def test_quiet_dim(self):
        self.assertEqual(self.replay([0,None],[0,1,1],[703]*3)[1],[352])

    def test_no_stale_step(self):
        self.assertEqual(self.replay([5000,None,5000,None],[0,1,1,1.1,3],
                                    [703]*3+[3255]*2)[1],[3255])

    def test_slider_during_write(self):
        self.assertFalse(self.replay([5000,None],[0,2],[703,703,900])[1])

    def test_manual_same_room(self):
        self.assertFalse(self.replay([125,125,155,None],[0,1,3,10],[703,500,500,500])[1])

    def test_manual_bright_room(self):
        self.assertEqual(self.replay([125,None,5000,None],[0,1,4,6,6],
                                     [703,500,500,500,500])[1],[3256])

    def test_panel_off(self):
        self.assertEqual(self.replay([5000],[0],[],False),("off",[]))
        with patch.object(b,"power",return_value=False), patch.object(b,"sensor") as s:
            self.assertEqual(b.session(),"off")
            s.assert_not_called()

    def test_refresh(self):
        result,writes=self.replay([5000,None,None,None],[0,2,2,7,12],[703]*3+[3255]*2)
        self.assertEqual((result,writes),(("refresh",3255),[3255]))

if __name__=="__main__":
    unittest.main()
