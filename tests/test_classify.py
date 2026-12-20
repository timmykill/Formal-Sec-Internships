"""Real postings that the keyword rules got wrong at some point, or must keep getting right."""
import unittest

from scraper.classify import desc_topics, eligibility, keep, kind_of, tier_of, topics_of
from scraper.run import _drop_board_copies


def tier(title, desc="", curated=False):
    tags = topics_of(title)
    return tier_of(tags, desc_topics(desc, tags, curated))


class Kind(unittest.TestCase):
    def test_kinds(self):
        for title, kind in [
            ("Research Intern (Formal Methods)", "internship"),
            ("AI Scientist - (Internship, Masters or Phd)", "internship"),
            ("Student Researcher, PhD, Winter-Summer 2027", "internship"),
            ("2027 Applied Scientist Internship – PhD, Amazon University Talent Acquisition", "internship"),
            ("2027 Applied Science Internship - Automated Reasoning, PhD Student Science Recruiting", "internship"),
            ("Stage – Projet IA pour l'aide à la preuve formelle", "internship"),
            ("Anthropic Fellows Program, AI Safety & Security", "fellowship"),
            ("AI Research Resident", "fellowship"),
            ("Applied Scientist - Formal Methods, EMEA", "team"),
            ("Finance Fellow - Human Frontier Collective", None),
            ("Legal Operations Intern", None),
            ("PhD Position F/M Code and Proof Generation with Large Language Models", None),
            ("Ph.D. student in Formal Methods and Design Automation for Cryptography", None),
            ("PhD Student Researcher Intern, Formal Methods", "internship"),
            ("Postdoc in proof automation", None),
            ("Internal Event Manager - Paris", None),
        ]:
            self.assertEqual(kind_of(title), kind, title)


class Tier(unittest.TestCase):
    def test_match(self):
        self.assertEqual(tier("Applied Scientist - Formal Methods, EMEA", "LLMs, language models, Lean, theorem proving"), "match")
        self.assertEqual(tier("AI Compiler Formal Verification Intern"), "match")
        self.assertEqual(tier("Stage - Vérification formelle de code logiciel généré par IA F/H"), "match")
        self.assertEqual(tier("Research Intern", "We train LLMs and language models to write Dafny and Verus proofs"), "match")

    def test_formal_only(self):
        self.assertEqual(tier("Intern - Formal Methods", "Coq"), "formal")

    def test_boilerplate_is_not_formal(self):
        self.assertIsNone(tier("Software Development Engineer Intern", "Skills: Prompt Engineering, Automated Reasoning, Embedded"))
        self.assertIsNone(tier("PCBA Engineer", "Experience with SMT manufacturing and Lean Six Sigma, lean startup"))
        self.assertIsNone(tier("Quality Engineer", "lean on us to solve it, formal education"))

    def test_security(self):
        self.assertEqual(tier("Research Intern, Formal Verification of Cryptographic Protocols"), "security")
        self.assertEqual(tier("Stage - Méthodes formelles pour la cybersécurité"), "security")
        self.assertEqual(tier("Intern", "Verify cryptography with EasyCrypt and Jasmin"), "security")
        self.assertEqual(tier("Formal Verification Intern, Hardware Security"), "security")
        # with AI it stays a full match, and keeps the topic so that the page can list it under both
        self.assertEqual(tier("LLM agents for formal verification of smart contracts, intern"), "match")
        self.assertIn("security", topics_of("LLM agents for formal verification of smart contracts, intern"))
        # security without formal methods is not tracked, and boilerplate is not security
        self.assertIsNone(tier("Security Research Internship", "vulnerabilities, smart contracts"))
        self.assertEqual(tier("Stage : Modélisation formelle de la couche de sécurité du protocole RaSTA", "méthodes formelles, preuve de programmes"), "formal")
        self.assertEqual(tier("Intern - Formal Methods", "Social security number, security clearance, job security"), "formal")

    def test_hardware(self):
        self.assertEqual(tier("Formal Verification Engineer Intern", "RTL, SystemVerilog, UVM"), "hardware")
        self.assertIsNone(tier("Design Verification Intern", "UVM"))

    def test_teams(self):
        self.assertTrue(keep("team", "match", "Research Engineer, Formal Methods"))
        self.assertFalse(keep("team", "match", "Executive Assistant to CEO"))
        self.assertTrue(keep("team", "security", "Formal Methods Engineer, Cryptography"))
        self.assertFalse(keep("team", "formal", "Formal Methods Engineer"))


class Eligibility(unittest.TestCase):
    def check(self, title, desc, want):
        self.assertEqual(eligibility("internship", title, desc)[0], want, title or desc)

    def test_labels(self):
        self.check("AI Scientist - (Internship, Masters or Phd)", "", "phd")
        self.check("Research Intern", "Currently enrolled in a Master's or PhD program", "phd")
        self.check("Student Researcher, BS/MS, Winter-Summer 2027", "PhD students have another posting", "no")
        self.check("2027 Applied Scientist Internship – Masters, Amazon University Talent Acquisition", "", "no")
        self.check("Intern", "You are currently enrolled in a university", "students")
        self.check("Intern", "", "unknown")


class Dedup(unittest.TestCase):
    def test_board_copies(self):
        def j(c, t):
            return {"company": c, "title": t}
        jobs = {"1": j("Harmonic", "Research Engineer, Formal Methods"),
                "2": j("FVjobs · Harmonic", "Research Engineer - Formal Methods"),
                "3": j("FVjobs · Thales", "Research Engineer, Formal Methods")}
        _drop_board_copies(jobs, {"FVjobs"})
        self.assertEqual(sorted(jobs), ["1", "3"])


if __name__ == "__main__":
    unittest.main()
