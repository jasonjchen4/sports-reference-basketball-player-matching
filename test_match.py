import unittest
from match import rank, name, evaluate, edits

def pair(a,b,school='b',year=2025,cls='SO'):
    return rank([(a,2024,'a','FR',25),(b,year,school,cls,28)])

class Matching(unittest.TestCase):
    def test_alias(self):
        self.assertEqual(name('samuel-johnson-1'),name('sam-johnson-2'))
    def test_typo(self):
        self.assertEqual(edits('lee','leigh'),3)
        self.assertEqual(pair('ann-lee-1','ann-li-2'),[])
        self.assertEqual(pair('ann-lee-1','ann-leea-2')[0][3],'review')
    def test_namesake(self):
        self.assertEqual(pair('jo-lee-1','jo-lee-2',year=2024)[0][3],'low')
    def test_surname(self):
        self.assertEqual(pair('liz-kim-1','liz-chen-1','a')[0][3],'review')
        self.assertEqual(pair('liz-kim-1','liz-chen-1'),[])
    def test_repeat(self):
        self.assertEqual(pair('jo-lee-1','jo-lee-2',year=2026,cls='FR')[0][3],'review')
    def test_class_jump(self):
        self.assertEqual(pair('jo-lee-1','jo-lee-2',cls='SR')[0][3],'low')
    def test_split(self):
        rows=[('jo-lee-1',2024,'a','FR',25),('jo-lee-1',2026,'b','SO',20)]
        self.assertTrue(next(evaluate(rows))[2])
        self.assertFalse(next(evaluate(rows,True))[2])
