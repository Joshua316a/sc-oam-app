with open('SettingsCanvas.tsx', 'r') as f:
    content = f.read()

# Fix line 2285: apiBase -> API_BASE inside renderAgentsTab call inside renderTabContent
content = content.replace(
    'return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn(\'agents\'), apiBase, setDisposedAgents, setAgentsError);',
    'return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn(\'agents\'), API_BASE, setDisposedAgents, setAgentsError);'
)

# Fix line 2426: apiBase -> API_BASE inside renderTabContent  
content = content.replace(
    'return renderAgentConfigTab(discoveredAgents, agentsLoading, agentsError, apiBase, agentConfigs, setAgentConfig);',
    'return renderAgentConfigTab(discoveredAgents, agentsLoading, agentsError, API_BASE, agentConfigs, setAgentConfig);'
)

# Fix line 2490: apiBase -> API_BASE inside renderTabContent  
content = content.replace(
    'return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn(\'agents\'), apiBase, setDisposedAgents, setAgentsError);',
    'return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn(\'agents\'), API_BASE, setDisposedAgents, setAgentsError);'
)

# Fix line 2494: apiBase -> API_BASE inside renderTabContent  
content = content.replace(
    'return <NetworkServicesTab services={s.networkServices} canEdit={canEditFn(\'network-services\')} setDirty={setDirty} discoveredAgents={discoveredAgents} apiBase={apiBase} />',
    'return <NetworkServicesTab services={s.networkServices} canEdit={canEditFn(\'network-services\')} setDirty={setDirty} discoveredAgents={discoveredAgents} apiBase={API_BASE} />'
)

# Fix line 2509: API_BASE -> apiBase inside setAgentConfig function body
content = content.replace(
    'const res = await fetch(`${API_BASE}/api/agents/${agentId}/config`)',
    'const res = await fetch(`${apiBase}/api/agents/${agentId}/config`)'
)

with open('SettingsCanvas.tsx', 'w') as f:
    f.write(content)
print('Done')
