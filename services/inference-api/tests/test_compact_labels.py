"""Regression cases captured from the local Qwen service's real video run."""
import importlib.util
import json
from pathlib import Path
import unittest

spec = importlib.util.spec_from_file_location('compact_labels', Path(__file__).resolve().parents[1] / 'integration/compact_labels.py')
compact = importlib.util.module_from_spec(spec)
spec.loader.exec_module(compact)

class CompactLabelsTests(unittest.TestCase):
    def parse(self, answer):
        job = dict(track_id=7, evidence_frames=[42], label_choices=dict(bases=['car','truck'], subtypes=['sedan','SUV','flatbed truck'], colors=['white','silver']))
        result = compact.expand_answers({'batches':[{'answer':answer}]}, [job])
        self.assertEqual(result['batches'][0]['raw_compact_answer'], answer)
        row = json.loads(result['batches'][0]['answer'])['track_predictions'][0]
        self.assertEqual(row['track_id'], 7)
        self.assertEqual(row['evidence_frames'], [42])
        return row

    def test_observed_arrays_fences_and_trailing_text(self):
        for answer in ['["truck","flatbed truck","white",0.95,0.98]', '["car","sedan","silver",0.95,0.98]', '```json\n["car","sedan","silver",0.95,0.98]\n```', '["car","sedan","silver",0.95,0.98] Explanation.','[car,"sedan","silver",0.95,0.98]', '[car,SUV,white,0.95,0.98]']:
            with self.subTest(answer=answer):
                self.assertEqual(self.parse(answer)['confidence'], .95)

    def test_no_color_unknown_and_existing_object(self):
        self.assertEqual(self.parse('[car,"sedan",0.95,0.98]')['attributes'], {})
        self.assertEqual(self.parse('[unknown,unknown,unknown,0.1,0.2]')['class_label'], 'unknown')
        row=self.parse('[{"base":"car","subtype":"sedan","color":"silver","base_confidence":0.95,"subtype_confidence":0.98}]')
        self.assertEqual(row['attributes'], {'color':'silver'})

    def test_reject_malformed_unsafe_and_invalid_scores(self):
        for answer in ['[base,subtype,color,base_confidence,subtype_confidence]', '[evil,sedan,white,.95,.98]', '[car,sedan,white,true,0.98]', '[car,sedan,white,NaN,0.98]', '[car,sedan,white,Infinity,0.98]', '[car,sedan,white,-0.1,0.98]', '[car,sedan,white,1.1,0.98]', '["car","sedan","white",0.95,0.98,42]', '[car,sedan,white,0.95]', '[car,sedan,white,0.95,', '[__import__("os"),sedan,white,0.95,0.98]']:
            with self.subTest(answer=answer), self.assertRaises(ValueError): self.parse(answer)

if __name__ == '__main__': unittest.main(verbosity=2)
