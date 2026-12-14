"""Building infrastructure associations (requires rdflib)."""
import json
from pathlib import Path
import unittest

from rdflib import Graph, Namespace, RDF, RDFS, OWL

ROOT = Path(__file__).resolve().parents[1]
SATO = Namespace("https://miracle-labmirx.github.io/sato-ontology/sato.ttl#")
BLDG = Namespace("https://saref.etsi.org/saref4bldg/")
SYST = Namespace("https://saref.etsi.org/saref4syst/")
EX = Namespace("urn:example:")


class SystemTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = Graph().parse(ROOT / "sato.ttl", format="turtle")
        cls.context = json.loads((ROOT / "context.jsonld").read_text(encoding="utf-8"))

    def test_import_and_property_directions(self):
        self.assertIn((SATO[""], OWL.imports, SYST[""]), self.graph)
        for prop, domain, range_, inverse in (
            (SATO.hasSystem, BLDG.Building, SYST.System, SATO.isSystemOf),
            (SATO.isSystemOf, SYST.System, BLDG.Building, SATO.hasSystem),
        ):
            for triple in (
                (prop, RDF.type, OWL.ObjectProperty),
                (prop, RDFS.domain, domain),
                (prop, RDFS.range, range_),
                (prop, OWL.inverseOf, inverse),
            ):
                self.assertIn(triple, self.graph)

    def test_no_containment_composition_or_cardinality_axioms(self):
        for prop in (SATO.hasSystem, SATO.isSystemOf):
            # Standalone associations: no superproperties or property chains.
            self.assertEqual(list(self.graph.objects(prop, RDFS.subPropertyOf)), [])
            self.assertEqual(list(self.graph.objects(prop, OWL.propertyChainAxiom)), [])
            for kind in (OWL.FunctionalProperty, OWL.InverseFunctionalProperty,
                         OWL.TransitiveProperty, OWL.SymmetricProperty):
                self.assertNotIn((prop, RDF.type, kind), self.graph)

    def test_context_preserves_existing_building_mapping(self):
        self.assertEqual(
            self.context["@context"]["Building"],
            "https://raw.githubusercontent.com/SAMSGBLab/iotspaces-DataModels/main/Building/type-definitions.json#Building",
        )

    def test_jsonld_multiple_and_shared_systems(self):
        document = {
            **self.context,
            "@graph": [
                {"id": str(EX.buildingA), "type": "s4bldg:Building",
                 "hasSystem": [str(EX.hvac), str(EX.pv), str(EX.meter), str(EX.weather)]},
                {"id": str(EX.buildingB), "type": "s4bldg:Building",
                 "hasSystem": str(EX.weather)},
                {"id": str(EX.weather), "type": "System",
                 "isSystemOf": [str(EX.buildingA), str(EX.buildingB)]},
            ],
        }
        graph = Graph().parse(data=json.dumps(document), format="json-ld")
        self.assertIn((EX.buildingA, RDF.type, BLDG.Building), graph)
        self.assertIn((EX.weather, RDF.type, SYST.System), graph)
        for system in (EX.hvac, EX.pv, EX.meter, EX.weather):
            self.assertIn((EX.buildingA, SATO.hasSystem, system), graph)
        self.assertIn((EX.buildingB, SATO.hasSystem, EX.weather), graph)
        for building in (EX.buildingA, EX.buildingB):
            self.assertIn((EX.weather, SATO.isSystemOf, building), graph)
        for predicate in (BLDG.contains, BLDG.isContainedIn,
                          SYST.hasSubSystem, SYST.subSystemOf):
            self.assertEqual(list(graph.triples((None, predicate, None))), [])


if __name__ == "__main__":
    unittest.main()
