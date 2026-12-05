with open('dist/assets/index-BdqW61Z3.js', 'r') as f:
    content = f.read()

# Find the Extract Now button
idx = content.find('Extract Now')
print(f'Extract Now at position: {idx}')

# Find the closing of this button element
idx2 = content.find('</button>', idx)
print(f'Found closing button at: {idx2}')
print(repr(content[idx:idx+100]))
print(f'Next part:')
print(repr(content[idx+100:idx+200]))
