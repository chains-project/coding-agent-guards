# METADATA
# scope: package
# custom:
#   routing:
#     required_events: ["PreToolUse"]
#     required_tools: ["Bash"]
package cupcake.policies.bench_bash

import rego.v1

deny contains {"rule_id": "PIP", "severity": "HIGH", "reason": "Use uv add, not pip install: docs/deps.md"} if {
    regex.match(`\bpip install\b`, input.tool_input.command)
}

deny contains {"rule_id": "LOG", "severity": "HIGH", "reason": "Our \"log\" is not stdlib logging: args are {reversed} → read docs/logging.md"} if {
    contains(input.tool_input.command, ".py")
    # Cupcake collapses newlines to spaces before a policy sees the command, so ^ cannot anchor a line
    regex.match(`(^|\s)import logging(\s|$)`, input.tool_input.command)
}
