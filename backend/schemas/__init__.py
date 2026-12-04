"""Pydantic schemas (hợp đồng dữ liệu của API)."""
from backend.schemas.admin import ArchiveIn, JobOut, OptimizeImagesIn, OrphanDeleteIn
from backend.schemas.ai import (
    AiDraft,
    AiSettingsIn,
    AiSettingsOut,
    AiTestIn,
    AiTestOut,
    GenerateSimilarIn,
    GenerateSimilarOut,
)
from backend.schemas.exam import (
    AvailabilityOut,
    ExamCreate,
    ExamDetail,
    ExamSettings,
    ExamSummary,
    MatrixIn,
    MatrixOut,
    ShuffleIn,
    SwapIn,
)
from backend.schemas.question import (
    OptionItem,
    QuestionCreate,
    QuestionDetail,
    QuestionOut,
    QuestionPage,
    QuestionUpdate,
    ResolveIdsIn,
    ResolveIdsOut,
    UsageItem,
)
from backend.schemas.system import (
    DataDirIn,
    DataDirOut,
    FolderIn,
    FolderInfo,
    PickFolderIn,
    PickFolderOut,
    SystemInfo,
)
from backend.schemas.taxonomy import (
    NextSmartIdOut,
    NodeCreate,
    NodeOut,
    NodeUpdate,
    ReorderIn,
    TreeNodeOut,
    TreeOut,
)

__all__ = [
    "ArchiveIn", "JobOut", "OptimizeImagesIn", "OrphanDeleteIn",
    "DataDirIn", "DataDirOut", "FolderIn", "FolderInfo", "PickFolderIn", "PickFolderOut", "SystemInfo",
    "AiDraft", "AiSettingsIn", "AiSettingsOut", "AiTestIn", "AiTestOut", "GenerateSimilarIn", "GenerateSimilarOut",
    "ExamCreate", "ExamDetail", "ExamSummary", "ExamSettings", "ShuffleIn",
    "MatrixIn", "MatrixOut", "AvailabilityOut", "SwapIn",
    "OptionItem", "QuestionCreate", "QuestionDetail", "QuestionOut", "QuestionPage",
    "QuestionUpdate", "ResolveIdsIn", "ResolveIdsOut", "UsageItem",
    "NextSmartIdOut", "NodeCreate", "NodeOut", "NodeUpdate", "ReorderIn", "TreeNodeOut", "TreeOut",
]
