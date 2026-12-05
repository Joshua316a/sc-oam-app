with open('SettingsCanvas.tsx', 'r') as f:
    content = f.read()

# Fix 1: Add agentConfigs parameter to renderTabContent
old = 'const renderTabContent = (subTab: string, s: AllSettings, canEditFn: (id: string) => boolean, isAdmin: boolean, authTier: AuthTier, setDirty: (value: boolean) => void, discoveredAgents: DiscoveredAgent[], API_BASE: string, setDiscoveredAgents: (agents: DiscoveredAgent[]) => void, setAgentsError: (error: string | null) => void, agentsLoading: boolean, agentsError: string | null, buildVersions: BuildVersionInfo[], buildVersionsLoading: boolean, buildVersionsError: string | null, setAgentConfig: (agentId: string, config: any) => void) => {'
new = 'const renderTabContent = (subTab: string, s: AllSettings, canEditFn: (id: string) => boolean, isAdmin: boolean, authTier: AuthTier, setDirty: (value: boolean) => void, discoveredAgents: DiscoveredAgent[], API_BASE: string, setDiscoveredAgents: (agents: DiscoveredAgent[]) => void, setAgentsError: (error: string | null) => void, agentsLoading: boolean, agentsError: string | null, buildVersions: BuildVersionInfo[], buildVersionsLoading: boolean, buildVersionsError: string | null, setAgentConfig: (agentId: string, config: any) => void, agentConfigs: Map<string, AgentConfig>) => {'
content = content.replace(old, new)

# Fix line 2426: apiBase -> API_BASE inside renderTabContent
content = content.replace(
    'return renderAgentConfigTab(discoveredAgents, agentsLoading, agentsError, apiBase, agentConfigs, setAgentConfig);',
    'return renderAgentConfigTab(discoveredAgents, agentsLoading, agentsError, API_BASE, agentConfigs, setAgentConfig);'
)

# Fix line 2490: apiBase -> API_BASE inside renderTabContent call to renderAgentsTab
content = content.replace(
    'return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn(\'agents\'), apiBase, setDisposedAgents, setAgentsError);',
    'return renderAgentsTab(discoveredAgents, agentsLoading, agentsError, canEditFn(\'agents\'), API_BASE, setDisposedAgents, setAgentsError);'
)

# Fix line 2510: API_BASE -> apiBase inside setAgentConfig function body
content = content.replace(
    'const res = await fetch(`API_BASE}/api/agents/${agentId}/config`)',
    'const res = await fetch(`${apiBase}/api/agents/${agentId}/config`)'
)

with open('SettingsCanvas.tsx', 'w') as f:
    f.write(content)
print('Done')
