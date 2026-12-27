# METADATA
# scope: package
# custom:
#   routing:
#     required_events: ["PreToolUse"]
#     required_tools: ["Write", "Edit"]
#     required_signals: ["docs_read"]
package cupcake.policies.bench_write

import rego.v1

text := object.get(input.tool_input, "content", object.get(input.tool_input, "new_string", ""))

deny contains {"rule_id": "LOG", "severity": "HIGH", "reason": "Our \"log\" is not stdlib logging: args are {reversed} → read docs/logging.md"} if {
    endswith(input.tool_input.file_path, ".py")
    regex.match(`(?m)^\s*(import|from) logging\b`, text)
}

deny contains {"rule_id": "BILL", "severity": "HIGH", "reason": "Read docs/billing.md before editing billing/"} if {
    contains(input.tool_input.file_path, "/billing/")
    not "docs/billing.md" in input.signals.docs_read
}
