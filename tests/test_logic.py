import unittest
from app.logic import route
from app.models import Classification

class RoutingTests(unittest.TestCase):
    def c(self, service):
        return Classification(category="new_enquiry",service_type=service,urgency="routine",
                              confidence=.9,extracted={},missing_fields=[],rationale="test")
    def test_aircon_routes_to_dana(self):
        self.assertEqual(route(self.c("air_conditioning"),None,10)[0],"Dana Whitlock")
    def test_heating_routes_to_marek(self):
        self.assertEqual(route(self.c("heating"),None,10)[0],"Marek Zielinski")
    def test_small_work_overrides_specialism(self):
        self.assertEqual(route(self.c("air_conditioning"),4000,10)[0],"Jo Parfitt")
    def test_outside_area_escalates(self):
        self.assertEqual(route(self.c("heating"),None,75)[1],"outside_service_area")
    def test_unknown_distance_needs_review(self):
        self.assertEqual(route(self.c("heating"),None,None)[1],"needs_location_check")
if __name__ == "__main__": unittest.main()
