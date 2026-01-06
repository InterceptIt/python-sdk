"""MCP Semantic Convention Keys - Aligned with Server Phase 3.5"""


class MCPAttributes:
    """MCP attribute keys following OpenTelemetry naming patterns."""
    
    # Server attributes
    SERVER_NAME = "mcp.server.name"
    SERVER_VERSION = "mcp.server.version"
    SERVER_TRANSPORT = "mcp.server.transport"
    SERVER_CAPABILITIES = "mcp.server.capabilities"
    
    # Operation attributes
    OPERATION_TYPE = "mcp.operation.type"
    REQUEST_ID = "mcp.request.id"
    
    # Tool attributes
    TOOL_NAME = "mcp.tool.name"
    TOOL_ARGUMENTS = "mcp.tool.arguments"
    TOOL_RESULT = "mcp.tool.result"
    TOOL_RESULT_TYPE = "mcp.tool.result_type"
    
    # Resource attributes
    RESOURCE_URI = "mcp.resource.uri"
    RESOURCE_NAME = "mcp.resource.name"
    RESOURCE_MIME_TYPE = "mcp.resource.mime_type"
    RESOURCE_SIZE_BYTES = "mcp.resource.size_bytes"
    RESOURCE_CACHE_HIT = "mcp.resource.cache_hit"
    
    # Prompt attributes
    PROMPT_NAME = "mcp.prompt.name"
    PROMPT_ARGUMENTS = "mcp.prompt.arguments"
    PROMPT_DESCRIPTION = "mcp.prompt.description"
    
    # Error attributes
    ERROR_CODE = "mcp.error.code"
    ERROR_MESSAGE = "mcp.error.message"
    ERROR_DATA = "mcp.error.data"


class MCPOperationType:
    """MCP operation types."""
    
    INITIALIZE = "initialize"
    SHUTDOWN = "shutdown"
    LIST_TOOLS = "tools/list"
    CALL_TOOL = "tools/call"
    LIST_RESOURCES = "resources/list"
    READ_RESOURCE = "resources/read"
    SUBSCRIBE_RESOURCE = "resources/subscribe"
    LIST_PROMPTS = "prompts/list"
    GET_PROMPT = "prompts/get"
    CREATE_MESSAGE = "sampling/createMessage"
    SET_LEVEL = "logging/setLevel"


class MCPTransport:
    """MCP transport types."""
    
    STDIO = "stdio"
    SSE = "sse"
    WEBSOCKET = "websocket"
