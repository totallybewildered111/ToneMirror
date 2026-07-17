"""Common schemas: error responses and shared enums with Chinese labels."""

from enum import Enum

from pydantic import BaseModel


# --- Enums ---

class Scene(str, Enum):
    private_chat = "private_chat"
    workplace = "workplace"
    public_post = "public_post"
    customer_service = "customer_service"
    complaint = "complaint"
    academic = "academic"
    general = "general"


class Audience(str, Enum):
    specific_person = "specific_person"
    colleague = "colleague"
    manager = "manager"
    subordinate = "subordinate"
    friend = "friend"
    partner = "partner"
    general_public = "general_public"
    unknown = "unknown"


class Relationship(str, Enum):
    close = "close"
    equal = "equal"
    power_higher = "power_higher"
    power_lower = "power_lower"
    unfamiliar = "unfamiliar"
    unknown = "unknown"


# --- Chinese Label Mappings ---

SCENE_LABELS: dict[Scene, str] = {
    Scene.private_chat: "私聊",
    Scene.workplace: "职场",
    Scene.public_post: "公开发布",
    Scene.customer_service: "客服",
    Scene.complaint: "投诉",
    Scene.academic: "学术",
    Scene.general: "通用",
}

AUDIENCE_LABELS: dict[Audience, str] = {
    Audience.specific_person: "特定个人",
    Audience.colleague: "同事",
    Audience.manager: "上级",
    Audience.subordinate: "下属",
    Audience.friend: "朋友",
    Audience.partner: "伴侣",
    Audience.general_public: "公众",
    Audience.unknown: "未知",
}

RELATIONSHIP_LABELS: dict[Relationship, str] = {
    Relationship.close: "亲密",
    Relationship.equal: "平等",
    Relationship.power_higher: "对方权力更高",
    Relationship.power_lower: "对方权力更低",
    Relationship.unfamiliar: "不熟悉",
    Relationship.unknown: "未知",
}


# --- Error Response ---

class ErrorDetail(BaseModel):
    code: str
    message: str
    request_id: str | None = None


class ErrorResponse(BaseModel):
    error: ErrorDetail
