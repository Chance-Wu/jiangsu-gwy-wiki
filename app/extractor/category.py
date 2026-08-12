"""分类器（PROJECT_PLAN.md 第 28 节）。

优先级：规则 → 关键词 → 已有知识相似度 → LLM。
不依赖 LLM 即可完成全部基础分类。
"""

from __future__ import annotations

import logging

from app.core.enums import KnowledgeType
from app.core.exceptions import LLMError
from app.llm.client import LLMClient
from app.llm.prompts import classify_prompt, taxonomy_summary
from app.llm.schemas import CategorySuggestionLLM
from app.models.category import Category
from app.models.knowledge import Knowledge
from app.repository.markdown import MarkdownRepository
from app.services.taxonomy import TaxonomyStore

logger = logging.getLogger("gwyiki.classifier")

# 科目关键词：按优先级检查（先命中先得）
_SUBJECT_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("申论", ("申论", "大作文", "归纳概括", "提出对策", "应用文", "公文写作", "材料阅读", "热点分析", "答题结构", "答题语言")),
    ("公基", ("公共基础", "公基")),
    (
        "江苏特色",
        (
            "江苏省情",
            "江苏政策",
            "江苏时政",
            "江苏产业",
            "江苏发展战略",
            "苏南",
            "苏北",
            "苏中",
            "南京",
            "苏州",
            "无锡",
            "常州",
            "南通",
            "徐州",
            "连云港",
            "扬州",
            "泰州",
            "镇江",
            "盐城",
            "淮安",
            "宿迁",
            "江苏",
        ),
    ),
]

# 行测模块关键词（用于标题中没有分类节点名时的兜底）
_MODULE_KEYWORDS: list[tuple[str, tuple[str, ...]]] = [
    ("言语理解与表达", ("言语", "逻辑填空", "选词填空", "片段阅读", "语句表达", "语篇", "语句排序")),
    ("判断推理", ("判断", "图形推理", "定义判断", "类比推理", "逻辑判断", "论证", "削弱", "加强", "假言")),
    ("数量关系", ("数量", "数列", "等差", "等比", "工程问题", "行程", "排列组合", "概率", "容斥", "几何", "经济利润", "年龄", "鸡兔同笼", "最值")),
    ("资料分析", ("资料分析", "增长率", "增长量", "基期", "现期", "比重", "平均数", "倍数", "百分点", "隔年", "混合增长率", "同比", "环比", "截位")),
    ("常识判断", ("常识", "法律常识", "历史常识", "地理常识", "科技常识", "文化常识")),
]

# 政治时政关键词：标题/内容命中时归入 行测/常识判断/政治（此类内容高频出现
# "增长/发展"等通用词，不能走资料分析的节点匹配）
_POLITICAL_KEYWORDS = (
    "习近平新时代中国特色社会主义思想",
    "习近平",
    "党代会",
    "中全会",
    "政府工作报告",
    "全国两会",
    "时政",
    "两个一百年",
    "五位一体",
    "四个全面",
    "全面深化改革",
    "全面依法治国",
    "全面从严治党",
    "中央八项规定",
    "脱贫攻坚",
    "乡村振兴",
    "新发展理念",
    "国家公园",
    "碳中和",
    "碳达峰",
    "生物多样性",
    "生态文明",
)

# 文化关键词：命中时归入 行测/常识判断/文化
_CULTURAL_KEYWORDS = (
    "二十四节气",
    "节气",
    "传统节日",
    "非物质文化遗产",
    "端午节",
    "中秋节",
    "清明节",
    "春节",
    "唐诗",
    "宋词",
    "京剧",
    "书法",
    "四书五经",
    "四大发明",
)

# 逻辑关键词：命中时归入 行测/判断推理/逻辑判断
_LOGIC_KEYWORDS = (
    "韦恩图",
    "维恩图",
    "集合关系",
    "直言命题",
    "三段论",
    "假言命题",
    "联言命题",
    "选言命题",
    "模态命题",
    "逻辑推理",
)

# 申论热点关键词：命中时归入 申论/热点分析
_SHENLUN_TOPIC_KEYWORDS = (
    "公共管理",
    "放管服",
    "政务服务",
    "数字政府",
    "基层治理",
    "一网通办",
    "最多跑一次",
    "网格化",
    "枫桥经验",
    "接诉即办",
    "营商环境",
)

# 历史关键词：命中时归入 行测/常识判断/历史
_HISTORY_KEYWORDS = (
    "历史人物",
    "成语典故",
    "典故",
    "春秋战国",
    "秦汉",
    "三国时期",
    "隋唐",
    "宋元明清",
)

# 法律关键词：命中时归入 行测/常识判断/法律（优先于政治规则——法治文件属于法律类）
_LEGAL_KEYWORDS = (
    "法治政府",
    "法治国家",
    "法治社会",
    "法治中国",
    "依法治国",
    "依法行政",
    "行政执法",
    "行政处罚",
    "行政复议",
    "行政诉讼",
    "行政决策",
    "民法典",
    "宪法",
    "立法",
    "执法",
)

# 经济关键词：命中时归入 行测/常识判断/经济
_ECONOMIC_KEYWORDS = (
    "初次分配",
    "再分配",
    "三次分配",
    "共同富裕",
    "收入分配",
    "按劳分配",
    "市场经济",
    "宏观调控",
    "货币政策",
    "财政政策",
    "通货膨胀",
    "通货紧缩",
    "基尼系数",
    "供给侧",
    "国内生产总值",
)


class CategoryClassifier:
    """按第 28 节优先级给知识分到合法分类路径。"""

    def __init__(
        self,
        taxonomy: TaxonomyStore,
        llm: LLMClient | None = None,
        markdown: MarkdownRepository | None = None,
    ) -> None:
        self.taxonomy = taxonomy
        self.llm = llm
        self.markdown = markdown

    # ---------- 主入口 ----------

    def classify(self, title: str, content: str = "", allow_llm: bool = True) -> list[str]:
        """返回合法分类路径；无法判定时至少返回一级科目。

        优先级：科目 → 领域规则（法律/经济/政治）→ 节点匹配 → 模块兜底
        → 已有知识相似度 → LLM。
        领域规则优先于正文节点匹配：正文中的"增长/综合分析"等通用词会命中
        资料分析节点，而法律/经济/政治关键词是更明确的信号。
        """
        text = f"{title} {content[:1000]}".strip()

        # 1. 规则：科目（标题优先，正文兜底跳过"申论/公基"裸科目词）
        subject = self._detect_subject(title, content)
        if subject is None:
            return []

        # 2. 领域规则：法律/经济/政治/文化/逻辑内容 → 行测 细分
        #    （仅当标题未明确指向 申论/公基/江苏特色 时生效）
        #    标题命中优先于正文命中：正文可能引用其他领域的例词
        #    （如"韦恩图"知识举例"国家公园"），标题才是最可靠信号。
        _DOMAIN_RULES = (
            (_LEGAL_KEYWORDS, ("行测", "常识判断", "法律")),
            (_ECONOMIC_KEYWORDS, ("行测", "常识判断", "经济")),
            (_POLITICAL_KEYWORDS, ("行测", "常识判断", "政治")),
            (_CULTURAL_KEYWORDS, ("行测", "常识判断", "文化")),
            (_HISTORY_KEYWORDS, ("行测", "常识判断", "历史")),
            (_LOGIC_KEYWORDS, ("行测", "判断推理", "逻辑判断")),
            (_SHENLUN_TOPIC_KEYWORDS, ("申论", "热点分析")),
        )
        if not self._title_has_subject(title):
            for keywords, path in _DOMAIN_RULES:
                if any(kw in title for kw in keywords):
                    cat = self.taxonomy.get(path)
                    if cat is not None:
                        return list(cat.path)
            for keywords, path in _DOMAIN_RULES:
                if any(kw in text for kw in keywords):
                    cat = self.taxonomy.get(path)
                    if cat is not None:
                        return list(cat.path)

        # 3. 关键词：分类节点名匹配（标题优先，正文匹配要求名称 >= 3 字，
        #    避免"增长"等通用词在正文中误触发资料分析）
        matched = self._match_deepest_node(subject, title, content)
        if matched is not None:
            return list(matched)

        # 4. 关键词：模块级兜底（行测）
        module_path = self._match_module(subject, title, content)
        if module_path:
            return module_path

        # 5. 已有知识相似度：与已有知识标题归一化相同 → 沿用其分类
        similar_path = self._match_existing(title)
        if similar_path:
            return similar_path

        # 6. LLM（可选）
        if allow_llm and self.llm and self.llm.is_available():
            path = self._classify_by_llm(title, content)
            if path:
                return path

        return [subject]

    # ---------- 规则与关键词 ----------

    def _title_has_subject(self, title: str) -> bool:
        """标题是否明确指向 申论/公基/江苏特色（此时领域规则不应覆盖）。"""
        return self._detect_subject(title, "") != "行测"

    def _detect_subject(self, title: str, content: str) -> str | None:
        """科目检测：标题优先；正文兜底时跳过"申论/公基"等裸科目词，
        避免正文中的自指语境（如"……在申论中考查……"）把法律/经济等知识带偏。"""
        for subject, keywords in _SUBJECT_KEYWORDS:
            if any(kw in title for kw in keywords):
                return subject
        for subject, keywords in _SUBJECT_KEYWORDS:
            if any(kw in content for kw in keywords if kw != subject):
                return subject
        return "行测"

    def _match_deepest_node(self, subject: str, title: str, content: str) -> list[str] | None:
        """在科目子树内找名称出现在标题/正文中的最深分类节点。

        - 标题匹配：名称长度不限（「数列」这类 2 字节点名可信）
        - 正文匹配：名称须 >= 3 字，避免「增长」「比重」等通用词误触发
        叶子节点（无子分类）取父路径 —— 例如「增长率」归到 行测/资料分析/增长，
        避免出现 增长/增长率/增长率.md 这种冗余目录（第 71 节验收标准）。
        """

        def collect(source: str, min_len: int) -> list[Category]:
            result: list[Category] = []
            for cat in self.taxonomy.categories:
                if cat.subject != subject or cat.level < 2:
                    continue
                if cat.name and len(cat.name) >= min_len and cat.name in source:
                    result.append(cat)
            return result

        candidates = collect(title, min_len=1)
        if not candidates:
            candidates = collect(content, min_len=3)
        if not candidates:
            return None
        # 最深节点优先（增长率 > 资料分析），同层级取名称更长者
        best = max(candidates, key=lambda c: (c.level, len(c.name)))
        if self.taxonomy.children(best.path):
            return list(best.path)
        # 叶子节点：归到父级路径（增长率 → 行测/资料分析/增长，避免 增长/增长率/增长率.md 冗余目录）。
        # 但父级是一级科目时保留叶子（申论/大作文 这种扁平树），保留分类粒度。
        parent = best.parent_path
        if parent is not None and self.taxonomy.get(parent) is not None and len(parent) > 1:
            return list(parent)
        return list(best.path)

    def _match_module(self, subject: str, title: str, content: str) -> list[str] | None:
        if subject != "行测":
            return None
        # 标题优先（任意长度）；正文兜底要求关键词 >= 3 字，避免"比重/概率"等通用词误触发
        sources: list[tuple[str, int]] = [(title, 1), (content, 3)]
        for source, min_len in sources:
            for module, keywords in _MODULE_KEYWORDS:
                if any(len(kw) >= min_len and kw in source for kw in keywords):
                    cat = self.taxonomy.get((subject, module))
                    if cat is not None:
                        return list(cat.path)
        return None

    def _match_existing(self, title: str) -> list[str] | None:
        if self.markdown is None:
            return None
        from app.core.text import normalize_title

        normalized = normalize_title(title)
        for knowledge in self.markdown.get_all():
            if knowledge.category and normalize_title(knowledge.title) == normalized:
                return list(knowledge.category)
        return None

    # ---------- LLM ----------

    def _classify_by_llm(self, title: str, content: str) -> list[str]:
        try:
            result = self.llm.chat_json(
                "你是江苏省考知识分类器。",
                classify_prompt(title, content, taxonomy_summary(self.taxonomy)),
                CategorySuggestionLLM,
            )
        except LLMError as exc:
            logger.warning("LLM 分类失败，使用规则结果: %s", exc)
            return []
        if not result or not result.category:
            return []
        path = result.category
        if self.taxonomy.is_valid_path(path):
            return path
        resolved = self.taxonomy.resolve(path)
        return list(resolved.path) if resolved else []
