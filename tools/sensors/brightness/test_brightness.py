# SPDX-License-Identifier: GPL-2.0-only
"""Offline regression checks for #70. No desktop or sensor access."""
import unittest
from unittest.mock import patch
import brightness as b


class TestBrightness(unittest.TestCase):
    def test_cupboard(self):
        for (level,white),(_,grey) in zip(b.WHITE,b.GREY):
            self.assertAlmostEqual(white*(128/255)**b.gamma(level),grey)
        self.assertAlmostEqual(266-b.interp(b.WHITE,1758),125,delta=1)

    def test_position(self):
        o = dict(enabled=True,scale=2,rotation=1,size=dict(width=1080,height=2400),
                 pos=dict(x=1920,y=0))
        self.assertEqual(b.position(o),(2102,132))
        for r in (1,2,4,8):
            x,y=b.position(dict(o,rotation=r))
            width,height=(540,1200) if r in (1,4) else (1200,540)
            self.assertTrue(0 <= x-1920 <= width-32 and 0 <= y <= height-32)
        self.assertIsNone(b.position(dict(o,enabled=False)))
        self.assertIsNone(b.position(dict(o,scale=1)))

    def test_dwell(self):
        c=b.Control()
        self.assertIsNone(c.target(0,703,125,0))
        self.assertIsNone(c.target(1,703,5000,0))
        self.assertIsNone(c.target(2,703,5000,0))
        self.assertEqual(c.target(3,703,5000,0),879)
        c=b.Control()
        self.assertIsNone(c.target(0,1758,141.45,141.41))
        self.assertIsNone(c.target(4,1758,141.45,141.41))
        self.assertEqual(c.target(5,1758,141.45,141.41),1408)

    def replay(self, levels, on, leak, writes):
        with patch.object(b,"read_events",return_value=iter([266,None])), patch.object(
                b.time,"monotonic",side_effect=[0,0,6,6]), patch.object(
                b,"layout",return_value=(182,132)), patch.object(b,"power",return_value=on), patch.object(
                b,"current",side_effect=levels), patch.object(b,"sample",side_effect=leak), patch.object(
                b,"setlevel",side_effect=writes.append):
            return b.listen(None,1758)

    def test_quiet(self):
        writes=[]
        self.replay([1758]*3,True,[141,141],writes)
        self.assertEqual(writes,[1408])

    def test_changed_pixels(self):
        writes=[]
        self.replay([1758]*2,True,[141,0],writes)
        self.assertFalse(writes)

    def test_user_wins(self):
        writes=[]
        self.assertEqual(self.replay([1758,1758,950],True,[141,141],writes),"manual")
        self.assertFalse(writes)

    def test_panel_off(self):
        writes=[]
        self.assertEqual(self.replay([],False,[],writes),"off")
        self.assertFalse(writes)
        with patch.object(b,"power",return_value=False), patch.object(
                b,"current",return_value=500), patch.object(b,"sensor") as s:
            self.assertEqual(b.session(),"off")
            s.assert_not_called()


    def switches(self, events, leaks, times, level=703):
        writes=[]
        with patch.object(b,"read_events",return_value=iter(events)), patch.object(
                b.time,"monotonic",side_effect=[0,*times,99,99,99]), patch.object(
                b,"layout",return_value=(182,132)), patch.object(b,"power",return_value=True), patch.object(
                b,"current",return_value=level), patch.object(b,"sample",side_effect=leaks), patch.object(
                b,"setlevel",side_effect=writes.append):
            b.listen(None,level)
        return writes

    def test_lagged_app_switch(self):
        # [INFERRED] A transient drop starts a dim. New bright pixels are
        # then paired with the previous dark frame's 125 lux report.
        self.assertEqual(self.switches([90,125],[0,27],[0,6]),[])

    def test_alternating_content(self):
        self.assertEqual(self.switches([125,266,125,266],[0,141,0,141],[0,2,4,6],1758),[])

    def test_quiet_after_switch(self):
        self.assertEqual(self.switches([90,125,None],[0,27,27],[0,2,8]),[])

    def test_stable_new_scene_still_dims(self):
        self.assertEqual(self.switches([125,266,266,None],[0,141,141,141],[0,2,4,10],1758),[1408])

    def test_filter_does_not_cross_write(self):
        # A step from bright light back indoors should not cause a second increase.
        levels=iter([703,703,703,879,879,879,879])
        writes=[]
        with patch.object(b,"read_events",return_value=iter([5000,5000,250,None])), patch.object(
                b.time,"monotonic",side_effect=[0,0,3,3,6,12,12]), patch.object(
                b,"layout",return_value=(182,132)), patch.object(b,"power",return_value=True), patch.object(
                b,"current",side_effect=levels), patch.object(b,"sample",return_value=0), patch.object(
                b,"setlevel",side_effect=writes.append):
            b.listen(None,703)
        self.assertEqual(writes,[879])


if __name__=="__main__":
    unittest.main()
