with open('SettingsCanvas.tsx', 'r') as f:
    content = f.read()

# Fix all remaining backtick issues in string literals
replacements = [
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
    ("paddingBottom: '1rem'`", "padding-bottom: '1rem',"),
    ("paddingLeft: '1.5rem'`", "padding-left: '1.5rem',"),
    ("marginRight: '0.5rem'`", "margin-right: '0.5rem',"),
    ("marginLeft: '0.5rem'`", "margin-left: '0.5rem',"),
    ("marginTop: '0.5rem'`", "margin-top: '0.5rem',"),
    ("marginBottom: '0.25rem'`", "margin-bottom: '0.25rem',"),
    ("fontSize: '0.875rem`", "fontSize: '0.875rem',"),
]

for old, new in replacements:
    count = content.count(old)
    content = content.replace(old, new)
    if count > 0:
        print(f"Replaced {count} occurrences of: {old[:40]}...")

with open('SettingsCanvas.tsx', 'w') as f:
    f.write(content)

print("Done fixing backtick issues")