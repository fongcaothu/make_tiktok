"""Regression coverage for the automatic timeline handoff and source decisions."""
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock
ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / 'files/web'))
import webui as W
if getattr(W, 'ENGINE', None) is None:
    W.ENGINE = W.load_engine(ROOT/'files/engine/make_tiktok.py')

class TimelineUpgradeTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix='timeline_test_', dir=ROOT)
        self.addCleanup(self.tmp.cleanup)
        self.d = Path(self.tmp.name)
        W.init_project(self.d)
        self.tl = {'dur': 8, 'segments':[{'at':0,'dur':4,'text':'Toyota xe mới.'}, {'at':4,'dur':4,'text':'Khách chờ xe.'}],
                   'words':[{'at':0,'w':'Toyota'}, {'at':1,'w':'xe'}, {'at':2,'w':'mới.'}, {'at':4,'w':'Khách'}, {'at':5,'w':'chờ'}, {'at':6,'w':'xe.'}]}
        self.plan = [{'src':'a.jpg','dur':8,'in':0}]
        (self.d/'a.jpg').write_bytes(b'a')
        (self.d/'b.jpg').write_bytes(b'b')

    def test_confidence_and_lexical_quality_are_not_interchangeable(self):
        marks = [dict(index=0,quality='AUTO_PASS',match_score=.95),
                 dict(index=1,quality='NEEDS_REVIEW',match_score=.7),
                 dict(index=2,quality='MATCH',match_score=2.1)]
        scenes = [{'src':'a.jpg'}]*3
        stat = {'scene_matches':marks,'scene_claims':[{'voice':'Xe mới'}]*3}
        self.assertEqual(2,W.weak_scenes(scenes,stat))
        self.assertEqual([1,2],[r['index'] for r in W.red_scene_claims(scenes,stat)])

    def test_fill_never_replaces_a_verified_match(self):
        for quality in ('AUTO_PASS','PINNED','MATCH','DIRECT_MATCH'):
            scenes = [{'src':'a.jpg','dur':4,'visual_quality':quality} for _ in range(2)]
            scenes.append({'src':'','dur':4,'need':True})
            result=W.automation_fill_scenes(self.d,scenes)
            self.assertEqual(['a.jpg','a.jpg'],[r['src'] for r in result[:2]])
            self.assertEqual('NEEDS_REVIEW',result[2]['visual_quality'])

    def test_duplicate_files_do_not_reenter_fill_pool(self):
        (self.d/'b.jpg').write_bytes(b'a')
        result=W.automation_fill_scenes(self.d,[{'src':'','dur':4,'need':True} for _ in range(3)])
        self.assertEqual(1,len({r['src'] for r in result}))

    def test_external_clips_reach_video_planner_only(self):
        (self.d/'external.mp4').write_bytes(b'external')
        with mock.patch.object(W,'probe_duration',return_value=20):
            images=W.layout_media(self.d)
            all_media=W.layout_media(self.d,include_external_video=True)
        self.assertNotIn('external.mp4',[r['name'] for r in images])
        self.assertIn('external.mp4',[r['name'] for r in all_media])
        with mock.patch.object(W,'video_facts',return_value={}), \
             mock.patch.object(W,'clip_windows',side_effect=lambda f,v,*a:(v,[],{})), \
             mock.patch.object(W.VPL,'plan_blocks',return_value={'hook':[],'tail':[],'mid':[],'used':[],'skipped':[],'voice_at':0}) as planner:
            W.video_blocks(self.d,[],{},all_media,8,'Toyota','Xe',lambda *a:None)
        self.assertEqual('external.mp4',planner.call_args.args[0][0]['name'])

    def test_only_actual_voice_coverage_can_skip_search(self):
        base=[{'dur':4},{'dur':4}]
        # A long tail starts after the voice, therefore covers no voice scene.
        tail=[{'dur':8,'src':'image'}, {'dur':60,'src':'video','from_video':True}]
        self.assertEqual(set(),W.video_covered_scenes(base,tail,0))
        self.assertEqual({1},W.video_covered_scenes(base,[{'dur':4},{'dur':4,'src':'v','from_video':True}],0))
        self.assertEqual(set(),W.video_covered_scenes(base,[{'dur':2,'src':'v','from_video':True},{'dur':6}],0))

    def test_blank_timestamps_published_before_media_analysis(self):
        order=[]
        def source(*args,**kw):
            order.append('media')
            return [{'name':'a.jpg','kind':'image','alt':'Toyota xe mới Khách chờ xe'}]
        def step(rows,stage,scene=None,asset=None):
            order.append((stage,[dict(r) for r in rows]))
        with mock.patch.object(W,'layout_media',side_effect=source), \
             mock.patch.object(W,'scene_sources',return_value={'added':[]}), \
             mock.patch.object(W,'automation_expand_sources',return_value=[]), \
             mock.patch.object(W.MM,'load_asset_cache',return_value=([],0)):
            result,_=W.build_article_timeline(self.d,self.plan,self.tl,expand=False,motions=False,on_step=step)
        blank=order[0][1]
        self.assertEqual('Đã cắt cảnh theo lời đọc',order[0][0])
        self.assertTrue(all(r['need'] and not r['src'] for r in blank))
        self.assertEqual(8,sum(r['dur'] for r in blank))
        self.assertEqual([0,4],[r['at'] for r in blank])
        events=W.timeline_events(self.d)['events']
        self.assertEqual(list(range(1,len(events)+1)),[e['seq'] for e in events])
        self.assertTrue(any(e['scenes'] and not e['assets'] for e in events))
        self.assertTrue(any(e['assets'] for e in events))
        self.assertEqual(events[0]['selected'], [])
        selected = [e for e in events if e['selected']]
        self.assertTrue(selected)
        for event in selected:
            for i in event['selected']:
                self.assertTrue(event['rows'][i]['src'])
                self.assertFalse(event['rows'][i].get('need'))
        for event in events:
            if event['stage'].startswith('Đang phân tích'):
                self.assertEqual(event['selected'], [])
        self.assertEqual(8,sum(r['dur'] for r in result))
        W.save_plan(self.d,result)
        self.assertEqual(result,W.load_plan(self.d))

    def test_chosen_lexical_score_is_reported_not_best_candidate(self):
        tl={'dur':16,'words':[{'at':t,'w':w} for t,w in [(0,'Toyota'),(1,'hybrid'),(4,'Ford'),(5,'hybrid'),(8,'Toyota'),(9,'hybrid'),(12,'Toyota'),(13,'hybrid')]],
            'segments':[{'at':i,'dur':4} for i in (0,4,8,12)]}
        media=[{'name':'a.jpg','alt':'Toyota hybrid'}, {'name':'b.jpg','alt':'Ford hybrid'}, {'name':'c.jpg','alt':'Toyota'}]
        with mock.patch.object(W,'USE_PEN',100):
            result,stat=W.article_scene_layout([{'dur':16}],media,tl)
        self.assertEqual('c.jpg', result[2]['src'])
        self.assertAlmostEqual(1.288,stat['scene_matches'][2]['match_score'],places=3)
        self.assertEqual('NEEDS_REVIEW',result[2]['visual_quality'])
        self.assertEqual(1,W.weak_scenes(result,stat))

    def test_video_analysis_starts_after_blank_plan_is_published(self):
        snapshots=[]
        def analyze(*args):
            self.assertTrue(snapshots)
            self.assertTrue(all(not r['src'] for r in snapshots[0]))
            return 0
        with mock.patch.object(W,'media_segment_cache',side_effect=analyze) as analysis, \
             mock.patch.object(W,'scene_sources',return_value={'added':[]}), \
             mock.patch.object(W.MM,'load_asset_cache',return_value=([],0)):
            W.build_article_timeline(self.d,self.plan,self.tl,
                outputs=[{'name':'v.mp4','kind':'video'}],expand=False,motions=False,
                analyze_media=True,on_step=lambda rows,*a:snapshots.append([dict(r) for r in rows]))
        analysis.assert_called_once()

    def test_video_splits_do_not_shift_a_later_block(self):
        base=[{'src':'a.jpg','dur':4},{'src':'b.jpg','dur':4}]
        plan={'hook':[],'tail':[],'mid':[
            {'at':0,'take':1,'rows':[{'src':'v.mp4','dur':2,'in':0,'from_video':True},{'src':'a.jpg','dur':2,'in':0}]},
            {'at':1,'take':1,'rows':[{'src':'v.mp4','dur':4,'in':2,'from_video':True}]}],
            'used':[],'skipped':[],'voice_at':0}
        with mock.patch.object(W,'video_facts',return_value={}), \
             mock.patch.object(W,'clip_windows',side_effect=lambda f,v,*a:(v,[],{})), \
             mock.patch.object(W.VPL,'plan_blocks',return_value=plan):
            rows,_,_=W.video_blocks(self.d,base,{},[{'name':'v.mp4','kind':'video','dur':6}],8,'','',lambda *a:None)
        self.assertEqual(['v.mp4','a.jpg','v.mp4'],[r['src'] for r in rows])
        self.assertEqual([2,2,4],[r['dur'] for r in rows])

if __name__=='__main__':unittest.main()
