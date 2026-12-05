with open('SettingsCanvas.tsx', 'r') as f:
    content = f.read()

# Fix line 2490: apiBase -> API_BASE inside renderTabContent
content = content.replace(
    "return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn('agents'), apiBase, setDisposedAgents, setAgentsError);",
    "return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn('agents'), API_BASE, setDisposedAgents, setAgentsError);"
)

# Fix line 2510: API_BASE -> apiBase inside setAgentConfig
content = content.replace(
    'const res = await fetch(`$API_BASE/api/agents/${agentId}/config`)',
    'const res = await fetch(`$apiBase/api/agents/${agentId}/config`)'
)

with open('SettingsCanvas.tsx', 'w') as f:
    f.write(content)
print('Done')