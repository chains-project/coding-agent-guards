# METADATA
# scope: package
# custom:
#   routing:
#     required_events: ["PostToolUse"]
#     required_tools: ["Read"]
#     required_signals: ["docs_read"]
package cupcake.policies.bench_read

import rego.v1

add_context contains "Migrations must be reversible: read docs/migrations.md" if {
    contains(input.tool_input.file_path, "/migrations/")
}
