import unittest
from nutrient_network import allocate, bsf_meal, deficits, cash_surplus

class NetworkTests(unittest.TestCase):
    def test_bsf(self):
        self.assertAlmostEqual(bsf_meal(100,.76,.9,.25,.9,.7)["meal_dm_kg"],4.2)
    def test_allocation(self):
        result = allocate(100, {"N":.03}, {"plants":(.5,True,{"N":.4})})
        self.assertAlmostEqual(result["plants"]["N"],.6)
        self.assertAlmostEqual(deficits({"N":1},result)["N"],.4)
    def test_reject(self):
        with self.assertRaises(ValueError):
            allocate(100,{"N":.03},{"plants":(1,False,{"N":.4})})
        with self.assertRaises(ValueError):
            allocate(100,{"N":.03},{"a":(.6,True,{"N":1}),"b":(.6,True,{"N":1})})
        with self.assertRaises(ValueError):
            bsf_meal(100,.76,.9,.25,0,.7)
    def test_cash(self):
        self.assertEqual(cash_surplus(100,20,10,10,5,5),50)

if __name__ == "__main__":
    unittest.main()
