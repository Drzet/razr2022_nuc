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
        for lux,level in b.CURVE:
            c=b.Control()
            for t in range(20):
                added=(t%2)*b.interp(b.WHITE,level)
                self.assertIsNone(c.target(t,level,lux+added))

    def test_lagged_app_switch(self):
        c=b.Control()
        self.assertIsNone(c.target(0,1407,90))
        self.assertIsNone(c.target(6,1407,125))

    def test_reported_room(self):
        # Stress each reported raw value for a full dwell. This replays
        # inputs, not a prediction of light at a different panel setting.
        for level in (1407,1477):
            c=b.Control()
            for i,raw in enumerate([102.5,55.5,44.5,123,220.8,51.2,40.7,40.5]):
                for delay in (0,6):
                    self.assertIsNone(c.target(10*i+delay,level,raw))

    def test_recover_from_407(self):
        c=b.Control()
        self.assertIsNone(c.target(0,407,40.5))
        self.assertGreater(c.target(2,407,40.5),407)

    def test_leave_room(self):
        for raw,direction in [(4,-1),(500,1)]:
            c=b.Control()
            self.assertIsNone(c.target(0,1407,raw))
            self.assertGreater(direction*(c.target(6,1407,raw)-1407),0)

    def test_dwell(self):
        c=b.Control()
        for t in [0,1]:
            self.assertIsNone(c.target(t,703,5000))
        self.assertEqual(c.target(2,703,5000),984)
        self.assertIsNone(c.target(3,1758,141))
        self.assertIsNone(c.target(7,1758,141))
        self.assertEqual(c.target(8,1758,141),1429)

    def test_uncertain_direction(self):
        c=b.Control()
        for t in (0,6,12):
            self.assertIsNone(c.target(t,1407,220))

    def replay(self, events, times, levels, on=True):
        writes=[]
        with patch.object(b,"read_events",return_value=iter(events)), patch.object(
                b.time,"monotonic",side_effect=[0,*times]), patch.object(
                b,"power",return_value=on), patch.object(b,"current",side_effect=levels), patch.object(
                b,"setlevel",side_effect=writes.append):
            result=b.listen(None,703)
        return result,writes

    def test_quiet_bright(self):
        self.assertEqual(self.replay([5000,None],[0,2,2],[703]*3)[1],[984])

    def test_quiet_dim(self):
        self.assertEqual(self.replay([0,None],[0,5,5],[703]*3)[1],[422])

    def test_no_stale_step(self):
        self.assertEqual(self.replay([5000,None,11,None],[0,2,2,4,10],
                                    [703]*3+[984]*2)[1],[984])

    def test_slider_during_write(self):
        self.assertFalse(self.replay([5000,None],[0,2],[703,703,900])[1])

    def test_manual_same_room(self):
        self.assertFalse(self.replay([125,125,155,None],[0,1,3,10],[703,500,500,500])[1])

    def test_manual_bright_room(self):
        self.assertEqual(self.replay([125,None,5000,None],[0,1,4,6,6],
                                     [703,500,500,500,500])[1],[700])

    def test_panel_off(self):
        self.assertEqual(self.replay([5000],[0],[],False),("off",[]))
        with patch.object(b,"power",return_value=False), patch.object(b,"sensor") as s:
            self.assertEqual(b.session(),"off")
            s.assert_not_called()

    def test_refresh(self):
        result,writes=self.replay([5000,None,None,None],[0,2,2,7,12],[703]*3+[984]*2)
        self.assertEqual((result,writes),(("refresh",984),[984]))

if __name__=="__main__":
    unittest.main()
