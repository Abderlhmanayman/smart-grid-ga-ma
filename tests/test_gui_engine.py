import unittest
from src.models import SCENARIOS,get_scenario
from gui_engine import run,dispatch,validate,enabled_appliances,execution_plan
from unittest.mock import patch
from copy import deepcopy

class GuiTests(unittest.TestCase):
    def test_all_scenarios(self):
        for name in SCENARIOS:
            with self.subTest(name=name):
                s=get_scenario(name)
                out=run(s,{'population_size':10,'generations':3},42,['GA','MA'])
                for n,r in out.items():
                    m=r['metrics']; self.assertEqual(m['violations'],0)
                    masks=dispatch(r['schedule'],s)
                    for a,mask in zip(s['appliances'],masks):
                        self.assertEqual(sum(mask),a['duration_slots'])
                        self.assertTrue(all(a['earliest_start']<=i<a['latest_end'] for i,on in enumerate(mask) if on))
                    for i in range(24):
                        self.assertAlmostEqual(m['load_kw'][i],s['baseline'][i]+sum(a['power_kw']*mask[i] for a,mask in zip(s['appliances'],masks)))
                    if n!='Baseline':
                        self.assertLessEqual(m['fitness'],out['Baseline']['metrics']['fitness']+1e-9)
                        self.assertEqual(len(r['history']['best_fitness']),4)
    def test_custom(self):
        s=get_scenario('solar_summer_optimised'); s['prices']=[0.]*24; s['solar_gen']=[100.]*24
        for mode in ([],['GA'],['MA']):
            out=run(s,{'population_size':10,'generations':2},7,mode)
            self.assertEqual(set(out),{'Baseline',*mode})
            for r in out.values(): self.assertEqual(r['metrics']['cost'],0)
    def test_invalid(self):
        s=get_scenario('solar_summer_optimised'); s['appliances'][0]['duration_slots']=25
        with self.assertRaises(ValueError): validate(s)
        s=get_scenario('solar_summer_optimised'); s['prices'][0]=float('nan')
        with self.assertRaises(ValueError): validate(s)

    def test_enabled_filter_order_and_no_mutation(self):
        s=get_scenario('solar_summer_optimised')
        rows=[dict(a,enabled=i in (1,4)) for i,a in enumerate(s['appliances'])]
        saved=deepcopy(rows)
        selected=enabled_appliances(rows)
        self.assertEqual(selected,[s['appliances'][1],s['appliances'][4]])
        selected[0]['power_kw']=3
        self.assertEqual(rows,saved)
        self.assertEqual(enabled_appliances([]),[])
        with self.assertRaises(ValueError): enabled_appliances([{'enabled':None}])
        with self.assertRaises(ValueError): enabled_appliances([{'enabled':False}]*21)

    def test_zero_enabled(self):
        s=get_scenario('solar_summer_optimised')
        s['appliances']=enabled_appliances([dict(a,enabled=False) for a in s['appliances']])
        with patch('gui_engine.run_ga') as ga, patch('gui_engine.run_ma') as ma:
            out=run(s,{},42,['GA','MA'])
            ga.assert_not_called(); ma.assert_not_called()
        self.assertEqual(list(out),['Baseline'])
        r=out['Baseline']; m=r['metrics']
        self.assertEqual(r['schedule'],[])
        self.assertEqual(dispatch([],s),[])
        self.assertEqual(m['load_kw'],s['baseline'])
        expected=[max(0,b-sun) for b,sun in zip(s['baseline'],s['solar_gen'])]
        self.assertEqual(m['grid_kw'],expected)
        self.assertAlmostEqual(m['cost'],sum(v*p for v,p in zip(expected,s['prices'])))
        self.assertEqual(m['peak_grid'],max(expected))
        self.assertEqual(m['violations'],0)

    def test_single_shiftable_appliance(self):
        for initialization in ('random','sobol'):
            s=get_scenario('solar_summer_optimised')
            s['appliances']=enabled_appliances([dict(a,enabled=i==1) for i,a in enumerate(s['appliances'])])
            params=dict(population_size=10,generations=4,crossover_probability=1.,init_method=initialization)
            algorithms,effective,note=execution_plan(s,params,['GA','MA'])
            self.assertEqual(algorithms,['GA','MA']); self.assertEqual(effective['crossover_probability'],0.)
            self.assertEqual(params['crossover_probability'],1.)
            self.assertTrue(note)
            out=run(s,params,42,['GA','MA'])
            self.assertEqual(set(out),{'Baseline','GA','MA'})
            for r in out.values():
                self.assertEqual(len(r['schedule']),1)
                self.assertEqual(r['metrics']['violations'],0)
                self.assertEqual(sum(dispatch(r['schedule'],s)[0]),s['appliances'][0]['duration_slots'])

    def test_fixed_only(self):
        s=get_scenario('solar_summer_optimised'); s['appliances']=s['appliances'][:1]
        with patch('gui_engine.run_ga') as ga, patch('gui_engine.run_ma') as ma:
            out=run(s,{},42,['GA','MA'])
            ga.assert_not_called(); ma.assert_not_called()
        self.assertEqual(list(out),['Baseline'])
        self.assertEqual(dispatch([0],s),[[1]*24])
        for b,l in zip(s['baseline'],out['Baseline']['metrics']['load_kw']):
            self.assertAlmostEqual(l,b+s['appliances'][0]['power_kw'])

    def test_subset_real_load(self):
        s=get_scenario('solar_summer_optimised')
        s['appliances']=enabled_appliances([dict(a,enabled=i in (1,4,6)) for i,a in enumerate(s['appliances'])])
        out=run(s,dict(population_size=10,generations=4),42,['GA','MA'])
        for r in out.values():
            masks=dispatch(r['schedule'],s)
            self.assertEqual(len(masks),3)
            for h in range(24):
                self.assertAlmostEqual(r['metrics']['load_kw'][h],s['baseline'][h]+sum(a['power_kw']*mask[h] for a,mask in zip(s['appliances'],masks)))
