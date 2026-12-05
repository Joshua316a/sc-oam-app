#!/bin/sh
# Create stub modules required by scdatatools import chain (not on PyPI)
mkdir -p /usr/local/lib/python3.13/site-packages/nubia
mkdir -p /usr/local/lib/python3.13/site-packages/rsi/launcher

cat > /usr/local/lib/python3.13/site-packages/nubia/__init__.py << 'EOF'
class Nubia:
    def __init__(self, *args, **kwargs):
        pass
class Options:
    def __init__(self, *args, **kwargs):
        pass
class context:
    class Context:
        def __init__(self, *args, **kwargs):
            pass
    def __init__(self, *args, **kwargs):
        pass
class PluginInterface:
    def __init__(self, *args, **kwargs):
        pass
def add_argument(*args, **kwargs):
    pass
EOF

touch /usr/local/lib/python3.13/site-packages/rsi/__init__.py

cat > /usr/local/lib/python3.13/site-packages/rsi/launcher/__init__.py << 'EOF'
class LauncherAPI:
    def __init__(self, *args, **kwargs):
        pass
EOF

echo "Stub modules created"
