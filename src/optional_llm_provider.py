"""V1.1 真实 LLM Adapter 预留；Baseline V1 不导入或调用外部 SDK。"""

import os


class OptionalLLMProvider:
    """记录未来配置状态，但当前版本始终禁止真实调用。"""

    def __init__(self) -> None:
        self.requested = (
            os.getenv("USE_LLM", "false").strip().lower() == "true"
            and bool(os.getenv("OPENAI_API_KEY", "").strip())
        )
        self.enabled = False

    def generate(self, *_: object, **__: object) -> str:
        raise RuntimeError(
            "Baseline V1 未实现真实 LLM Adapter；请使用 template_grounded。"
        )

