"""Optional request-local graph. Never include chat or article text in graph events."""


def coordinate(retrieve, verify, *, strands):
    if not strands:
        candidate = retrieve()
        return verify(candidate) if candidate is not None else None
    try:
        from strands.multiagent import GraphBuilder
        from strands.multiagent.base import MultiAgentBase, MultiAgentResult, Status

        class Step(MultiAgentBase):
            def __init__(self, operation):
                super().__init__()
                self.operation = operation

            async def invoke_async(self, task, invocation_state=None, **kwargs):
                try:
                    self.operation()
                except Exception:
                    # Do not let the SDK log provider errors containing request data.
                    return MultiAgentResult(status=Status.FAILED)
                return MultiAgentResult(status=Status.COMPLETED, execution_count=1)

        state = {}

        def search():
            state["candidate"] = retrieve()

        def check():
            state["decision"] = verify(state["candidate"])

        builder = GraphBuilder()
        builder.add_node(Step(search), "retrieve")
        builder.add_node(Step(check), "review")
        builder.add_edge(
            "retrieve", "review", condition=lambda _: state.get("candidate") is not None
        )
        builder.set_max_node_executions(2)
        builder.set_entry_point("retrieve")
        result = builder.build()("local_lookup")
        if result.status != Status.COMPLETED:
            raise OSError()
        return None if state["candidate"] is None else state["decision"]
    except Exception:
        raise OSError("Local graph unavailable") from None
