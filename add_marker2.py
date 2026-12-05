with open('/Users/colin/Development/sc-oam-app/web/src/App.tsx', 'r') as f:
    content = f.read()

if 'BUILD_TEST_APP_2' not in content:
    content = content.replace(
        "import { ReferenceDbControl } from './components/Layout/ReferenceDbControl';",
        "// BUILD_TEST_APP_2\nimport { ReferenceDbControl } from './components/Layout/ReferenceDbControl';"
    )
    with open('/Users/colin/Development/sc-oam-app/web/src/App.tsx', 'w') as f:
        f.write(content)
    print('Added marker')
else:
    print('Marker already present')
