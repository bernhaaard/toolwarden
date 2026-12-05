#!/usr/bin/env python3
"""Fixtures for the subagent capability-separation checker."""
import unittest

from check_agents import check_agent, parse_frontmatter_tools


class TestCheckAgent(unittest.TestCase):
    def test_web_plus_write_violates_invariant_a(self):
        v = check_agent("researcher", ["WebSearch", "WebFetch", "Write"])
        self.assertTrue(any("Invariant A" in x for x in v), v)

    def test_web_plus_bash_violates_invariant_a(self):
        v = check_agent("researcher", ["WebFetch", "Bash"])
        self.assertTrue(any("Invariant A" in x for x in v), v)

    def test_write_plus_web_violates_invariant_b(self):
        v = check_agent("builder", ["Write", "Edit", "WebSearch"])
        self.assertTrue(any("Invariant B" in x for x in v), v)

    def test_readonly_web_agent_is_compliant(self):
        self.assertEqual(
            check_agent("researcher", ["Read", "Grep", "WebFetch", "WebSearch"]), [])

    def test_local_builder_without_web_is_compliant(self):
        self.assertEqual(check_agent("builder", ["Read", "Write", "Edit", "Bash"]), [])

    def test_wildcard_tools_violates_both(self):
        v = check_agent("kitchen-sink", ["*"])
        self.assertTrue(any("Invariant A" in x for x in v), v)
        self.assertTrue(any("Invariant B" in x for x in v), v)

    def test_empty_toolset_is_compliant(self):
        self.assertEqual(check_agent("noop", []), [])

    def test_mcp_web_tool_counts_as_web(self):
        v = check_agent("fetcher", ["mcp__tavily__tavily_search", "Write"])
        self.assertTrue(any("Invariant A" in x for x in v), v)

    def test_mcp_browser_tool_counts_as_web(self):
        v = check_agent("browser", ["mcp__playwright__browser_navigate", "Edit"])
        self.assertTrue(any("Invariant A" in x for x in v), v)


class TestParseFrontmatter(unittest.TestCase):
    def test_parses_comma_separated_tools(self):
        doc = "---\nname: x\ntools: Read, Grep, WebFetch\n---\nbody\n"
        self.assertEqual(parse_frontmatter_tools(doc), ["Read", "Grep", "WebFetch"])

    def test_parses_yaml_list_tools(self):
        doc = "---\nname: x\ntools:\n  - Read\n  - Write\n---\nbody\n"
        self.assertEqual(parse_frontmatter_tools(doc), ["Read", "Write"])

    def test_missing_tools_key_means_all_tools(self):
        doc = "---\nname: x\ndescription: y\n---\nbody\n"
        self.assertEqual(parse_frontmatter_tools(doc), ["*"])

    def test_no_frontmatter_means_all_tools(self):
        self.assertEqual(parse_frontmatter_tools("just a body\n"), ["*"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
