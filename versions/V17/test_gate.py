from gate import read,check
import unittest
class Gate(unittest.TestCase):
    def test_mutations(self):
        scene,geo,movie=map(read,['PipPlus-scene','PipPlus-geometry','Final-V17'])
        self.assertEqual(check(scene,geo,movie,True),[])
        for key,value in [('thick',1),('reopen_error',.1),('bones',0)]:
            self.assertTrue(check({**scene,key:value},geo,movie,True))
        for key,value in [('moving_meshes',0),('camera_travel',0),('unsupported',['foot']),('label',[.03,.51,.48])]:
            self.assertTrue(check(scene,{**geo,key:value},movie,True))
        self.assertTrue(check(scene,geo,{**movie,'measured':{'input_tp':0,'input_i':-16}},True))
