content = open('/Users/colin/Development/sc-oam-app/docs/aspirations/aspirations-tracker.md', 'r').read()

new_entry = """---

## 🚀 Deployment: Local Admin Authentication & Environment Naming via `run.sh`

### **Aspiration D101: Local Admin Authentication & Environment Naming via `run.sh`**

| **Summary** | Implement local admin authentication endpoint `POST /api/auth/local_admin/login` following existing 3-tier pattern, and add environment-specific Docker compose project names via `run.sh` with `--project-name sc-oam-app-${ENVIRONMENT}` to prevent container name conflicts between environments (dev, qa, prod) when running simultaneously. |
| **Reference** | `run.sh` |
| **Status** | ✅ Adopted — Working in QA environment |
| **Domain** | Deployment |

"""

# Find the position right after D100 section
idx = content.find('### **Aspiration D100: QA Environment Rebuild & Verification**')
if idx == -1:
    print('ERROR: Could not find Aspiration D100 header')
else:
    # Find the next --- after D100 section
    end_idx = content.find('\n---', idx)
    if end_idx == -1:
        print('ERROR: Could not find end marker')
    else:
        new_content = content[:end_idx] + new_entry + content[end_idx:]
        open('/Users/colin/Development/sc-oam-app/docs/aspirations/aspirations-tracker.md', 'w').write(new_content)
        print('Successfully added Aspiration D101')