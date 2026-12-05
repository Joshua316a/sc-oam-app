import re

with open('/Users/colin/Development/sc-oam-app/web/src/components/Layout/SettingsCanvas/SettingsCanvas.tsx', 'r') as f:
    content = f.read()

# Fix backtick issues - replace backtick in string literals with single quote
# Pattern: word'value\` -> 'value',  (backtick before closing paren/brace/comma)
fixes = [
    ("borderRadius: '0.375rem`", "borderRadius: '0.375rem',"),
    ("borderRadius: '0.25rem`", "borderRadius: '0.25rem',"),
    ("borderRadius: '0.5rem`", "borderRadius: '0.5rem',"),
    ("borderRadius: '0.75rem`", "borderRadius: '0.75rem',"),
    ("padding: '0.5rem`", "padding: '0.5rem',"),
    ("padding: '0.2rem 0.5rem`", "padding: '0.2rem 0.5rem',"),
    ("padding: '0.5rem 1rem`", "padding: '0.5rem 1rem',"),
    ("padding: '0.75rem`", "padding: '0.75rem',"),
    ("padding: '0.75rem 1rem`", "padding: '0.75rem 1rem',"),
    ("paddingBottom: '0.5rem`", "padding-bottom: '0.5rem',"),
    ("paddingTop: '0.5rem`", "padding-top: '0.5rem',"),
    ("paddingBottom: '1rem`", "padding-bottom: '1rem',"),
    ("paddingLeft: '1.5rem`", "padding-left: '1.5rem',"),
    ("marginRight: '0.5rem`", "margin-right: '0.5rem',"),
    ("marginLeft: '0.5rem`", "margin-left: '0.5rem',"),
    ("marginTop: '0.5rem`", "margin-top: '0.5rem',"),
    ("marginBottom: '0.25rem`", "margin-bottom: '0.25rem',"),
    ("fontSize: '0.875rem`", "fontSize: '0.875rem',"),
    ("fontSize: '0.7rem`", "fontSize: '0.7rem',"),
]

total = 0
for old, new in replacements:
    count = content.count(old)
    content = content.replace(old, new)
    total += count

with open('/Users/colin/Development/sc-oam-app/web/src/components/Layout/SettingsCanvas/SettingsCanvas.tsx', 'w') as f:
    f.write(content)

print(f"Fixed {total} backtick issues")