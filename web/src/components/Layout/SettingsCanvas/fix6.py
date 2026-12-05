with open('SettingsCanvas.tsx', 'r') as f:
    content = f.read()

content = content.replace(
    "return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn('agents'), apiBase, setDisposedAgents, setAgentsError);",
    "return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn('agents'), API_BASE, setDisposedAgents, setAgentsError);"
)

content = content.replace(
    'const res = await fetch(`\${API_BASE}/api/agents/${agentId}/config`)',
    'const res = await fetch(`\${apiBase}/api/agents/${agentId}/config`)'
)

with open('SettingsCanvas.tsx', 'w') as f:
    f.write(content)
print('Done')