import re

with open('create_logo_final_v22.py', 'r') as f:
    content = f.read()

# Fix common backtick issues in JSX style attributes
# Pattern: backtick after value in string literal, e.g. borderRadius: '0.375rem`,
content = content.replace("borderRadius: '0.375rem`", "borderRadius: '0.375rem',")
content = content.replace("borderRadius: '0.25rem`", "borderRadius: '0.25rem',")
content = content.replace("borderRadius: '0.5rem`", "borderRadius: '0.5rem',")
content = content.replace("borderRadius: '0.75rem`", "borderRadius: '0.75rem',")
content = content.replace("padding: '0.5rem`", "padding: '0.5rem',")
content = content.replace("padding: '0.2rem 0.5rem`", "padding: '0.2rem 0.5rem',")
content = content.replace("padding: '0.5rem 1rem`", "padding: '0.5rem 1rem',")
content = content.replace("width: '100%`", "width: '100%',")
content = content.replace("width: '120px`", "width: '120px',")
content = content.replace("width: '220px`", "width: '220px',")
content = content.replace("minWidth: '120px`", "minWidth: '120px',")
content = content.replace("padding: '1rem',`", "padding: '1rem',")
content = content.replace("padding: '0.5rem`,", "padding: '0.5rem',")
content = content.replace("padding: '0.5rem 1rem`,", "padding: '0.5rem 1rem',")
content = content.replace("padding: '0.75rem',`", "padding: '0.75rem',")
content = content.replace("padding: '0.75rem 1rem',`", "padding: '0.75rem 1rem',")
content = content.replace("paddingBottom: '0.5rem`", "padding-bottom: '0.5rem',")
content = content.replace(\"paddingTop: '0.5rem`\", \"padding-top: '0.5rem',\")
content = content.replace(\"paddingBottom: '1rem'\`\", \"padding-bottom: '1rem',\")
content = content.replace(\"paddingLeft: '1.5rem'\`\", \"padding-left: '1.5rem',\")
content = content.replace(\"marginRight: '0.5rem'\`\", \"margin-right: '0.5rem',\")
content = content.replace(\"marginLeft: '0.5rem'\`\", \"margin-left: '0.5rem',\")
content = content.replace(\"marginTop: '0.5rem'\`\", \"margin-top: '0.5rem',\")
content = content.replace(\"marginBottom: '0.25rem'\`\", \"margin-bottom: '0.25rem',\")
content = content.replace(\"borderBottom: '1px solid ${PANEL_BORDER}'\`\", \"borderBottom: '1px solid #2a2a3a',\")
content = content.replace(\"borderTop: '1px solid ${PANEL_BORDER}'\`\", \"borderTop: '1px solid #2a2a3a',\")
content = content.replace(\"borderLeft: '1px solid ${PANEL_BORDER}'\`\", \"borderLeft: '1px solid #2a2a3a',\")

with open('create_logo_final_v22.py', 'w') as f:
    f.write(content)

print('Fixed backtick issues')