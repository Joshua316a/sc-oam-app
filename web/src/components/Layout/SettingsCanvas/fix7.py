with open("SettingsCanvas.tsx", "r") as f:
    c = f.read()
c = c.replace("API_BASE/api/agents/${agentId}/config", "apiBase/api/agents/${agentId}/config")
with open("SettingsCanvas.tsx", "w") as f:
    f.write(c)
print("Done")
