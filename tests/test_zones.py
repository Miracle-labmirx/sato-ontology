"""Run with: python -m unittest discover -s tests -v (requires rdflib)."""
import json
from pathlib import Path
import unittest

from rdflib import Graph, Namespace, RDF, RDFS, OWL

ROOT = Path(__file__).resolve().parents[1]
SATO = Namespace("https://miracle-labmirx.github.io/sato-ontology/sato.ttl#")
BLDG = Namespace("https://saref.etsi.org/saref4bldg/")
EX = Namespace("urn:example:")


class ZoneTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.graph = Graph().parse(ROOT / "sato.ttl", format="turtle")
        cls.context = json.loads((ROOT / "context.jsonld").read_text(encoding="utf-8"))

    def test_zone_is_building_space(self):
        self.assertIn((SATO.Zone, RDF.type, OWL.Class), self.graph)
        self.assertIn((SATO.Zone, RDFS.subClassOf, BLDG.BuildingSpace), self.graph)
        self.assertIn((SATO[""], OWL.imports, BLDG[""]), self.graph)

    def test_property_directions_and_alignment(self):
        for prop, domain, range_, parent, inverse in (
            (SATO.hasZone, BLDG.BuildingSpace, SATO.Zone, BLDG.hasSpace, SATO.isZoneOf),
            (SATO.isZoneOf, SATO.Zone, BLDG.BuildingSpace, BLDG.isSpaceOf, SATO.hasZone),
        ):
            for triple in (
                (prop, RDF.type, OWL.ObjectProperty),
                (prop, RDFS.domain, domain),
                (prop, RDFS.range, range_),
                (prop, RDFS.subPropertyOf, parent),
                (prop, OWL.inverseOf, inverse),
            ):
                self.assertIn(triple, self.graph)

    def test_jsonld_spatial_examples(self):
        document = {
            **self.context,
            "@graph": [
                {"id": str(EX.energyZone), "type": "Zone",
                 "hasSpace": str(EX.room1), "hasZone": str(EX.thermalZone)},
                {"id": str(EX.room1), "hasZone": str(EX.occupiedZone),
                 "isSpaceOf": str(EX.energyZone)},
                {"id": str(EX.occupiedZone), "type": "Zone",
                 "isZoneOf": str(EX.room1)},
                {"id": str(EX.thermalZone), "type": "Zone",
                 "isZoneOf": str(EX.energyZone)},
                {"id": str(EX.analysis), "type": "Task",
                 "isDeployedAt": str(EX.energyZone)},
            ],
        }
        graph = Graph().parse(data=json.dumps(document), format="json-ld")
        for triple in (
            (EX.energyZone, RDF.type, SATO.Zone),
            (EX.energyZone, BLDG.hasSpace, EX.room1),
            (EX.room1, BLDG.isSpaceOf, EX.energyZone),
            (EX.room1, SATO.hasZone, EX.occupiedZone),
            (EX.occupiedZone, SATO.isZoneOf, EX.room1),
            (EX.energyZone, SATO.hasZone, EX.thermalZone),
            (EX.thermalZone, SATO.isZoneOf, EX.energyZone),
            (EX.analysis, SATO.isDeployedAt, EX.energyZone),
        ):
            self.assertIn(triple, graph)


if __name__ == "__main__":
    unittest.main()
