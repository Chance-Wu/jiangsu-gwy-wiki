"""分类器测试（第 28 节优先级）。"""

from __future__ import annotations

from app.extractor.category import CategoryClassifier
from app.services.taxonomy import TaxonomyStore


def classify(settings, title, content=""):
    return CategoryClassifier(TaxonomyStore(settings)).classify(title, content)


def test_growth_rate_classifies_to_growth(settings):
    """验收 C：增长率 → 行测/资料分析/增长"""
    assert classify(settings, "增长率") == ["行测", "资料分析", "增长"]


def test_growth_amount_classifies_to_growth(settings):
    assert classify(settings, "增长量") == ["行测", "资料分析", "增长"]


def test_arithmetic_sequence(settings):
    # 数列 是叶子节点，归到父级 数量关系（与增长率 → 增长 同理）
    assert classify(settings, "等差数列求和公式") == ["行测", "数量关系"]


def test_graph_reasoning(settings):
    assert classify(settings, "图形推理") == ["行测", "判断推理"]


def test_shenlun_essay(settings):
    assert classify(settings, "大作文开头写作技巧") == ["申论", "大作文"]


def test_jiangsu_features(settings):
    # 江苏特色 为扁平树，保留叶子分类粒度
    assert classify(settings, "江苏省情") == ["江苏特色", "江苏省情"]


def test_default_subject(settings):
    path = classify(settings, "随便一个陌生知识点")
    assert path and path[0] == "行测"


def test_content_keywords(settings):
    """标题无节点名时，从内容关键词分类。"""
    assert classify(settings, "资料分析", "比重与平均数计算方法") == ["行测", "资料分析"]


def test_political_content_to_changshi(settings):
    """政治时政内容 → 行测/常识判断/政治（不被正文中的"增长"等通用词带偏）。"""
    content = "习近平新时代中国特色社会主义思想明确了社会主要矛盾是人民日益增长的美好生活需要和不平衡不充分的发展之间的矛盾"
    assert classify(settings, "八个明确", content) == ["行测", "常识判断", "政治"]
    assert classify(settings, "四个全面", "全面从严治党、全面深化改革") == ["行测", "常识判断", "政治"]


def test_short_generic_word_not_matched_in_content(settings):
    """正文中的 2 字通用词（增长/比重）不应触发资料分析节点/模块匹配。"""
    content = "人民生活水平不断增长，比重持续提高，全面深化改革持续推进"
    assert classify(settings, "八个明确", content) == ["行测", "常识判断", "政治"]


def test_legal_content_to_law(settings):
    """法律/法治内容 → 行测/常识判断/法律。"""
    content = "法治政府建设实施纲要提出健全行政执法工作体系，全面推进严格规范公正文明执法"
    assert classify(settings, "法治政府建设实施纲要（2021-2025年）", content) == ["行测", "常识判断", "法律"]
    assert classify(settings, "行政处罚法", "行政处罚的实施机关与程序") == ["行测", "常识判断", "法律"]
    assert classify(settings, "重大行政决策程序与决策后评估") == ["行测", "常识判断", "法律"]


def test_economic_content_to_economy(settings):
    """经济/分配内容 → 行测/常识判断/经济。"""
    assert classify(settings, "初次分配、再分配、三次分配") == ["行测", "常识判断", "经济"]
    assert classify(settings, "共同富裕", "构建初次分配、再分配、三次分配协调配套的基础性制度安排") == ["行测", "常识判断", "经济"]


def test_self_reference_subject_not_hijacked(settings):
    """正文中的"申论"自指不应劫持科目（法律内容仍归 常识判断/法律）。"""
    content = "该知识点在申论与行测常识中均可能考查，网络虚拟财产受民法典保护"
    assert classify(settings, "网络虚拟财产保护（民法典第127条）", content) == ["行测", "常识判断", "法律"]


def test_shenlun_title_still_detected(settings):
    """标题含申论关键词仍正常归 申论。"""
    assert classify(settings, "申论大作文开头技巧")[0] == "申论"
    assert classify(settings, "归纳概括题作答方法")[0] == "申论"


def test_common_node_word_in_content_not_hijack(settings):
    """正文出现"综合分析"等资料分析节点名时，法律规则仍优先（领域规则先于节点匹配）。"""
    content = "分析路径：问题-原因-对策；网络虚拟财产受民法典保护，需加快确权立法"
    assert classify(settings, "网络虚拟财产保护", content) == ["行测", "常识判断", "法律"]


def test_eco_policy_to_politics(settings):
    """生态时政（国家公园等）→ 行测/常识判断/政治。"""
    assert classify(settings, "国家公园体制", "第一批国家公园实行统一规范高效的管理体制") == ["行测", "常识判断", "政治"]
    assert classify(settings, "碳中和与碳达峰") == ["行测", "常识判断", "政治"]


def test_cultural_content_to_culture(settings):
    """文化内容（二十四节气等）→ 行测/常识判断/文化。"""
    assert classify(settings, "二十四节气") == ["行测", "常识判断", "文化"]
    assert classify(settings, "传统节日", "中秋节吃月饼赏月") == ["行测", "常识判断", "文化"]


def test_logic_content_to_logic(settings):
    """逻辑内容（韦恩图等）→ 行测/判断推理/逻辑判断。"""
    assert classify(settings, "韦恩图", "用圆表示集合及其关系的图示") == ["行测", "判断推理", "逻辑判断"]
    assert classify(settings, "直言命题与三段论") == ["行测", "判断推理", "逻辑判断"]


def test_title_hit_wins_over_content(settings):
    """标题命中领域规则优先：正文引用他领域例词不干扰（韦恩图举例国家公园）。"""
    content = "国家公园管理机构与其他部门职责无交叉，属全异关系"
    assert classify(settings, "韦恩图（集合关系）", content) == ["行测", "判断推理", "逻辑判断"]
    # 反向：国家公园知识正文提到韦恩图，仍归政治
    content2 = "集合关系（韦恩图）考点：管理机构与其他部门外部相切"
    assert classify(settings, "国家公园体制", content2) == ["行测", "常识判断", "政治"]


def test_shenlun_topic_to_hotspot(settings):
    """公共管理热点 → 申论/热点分析。"""
    assert classify(settings, "公共管理新举措的共同点") == ["申论", "热点分析"]
    assert classify(settings, "放管服改革", "深化政务服务改革，优化营商环境") == ["申论", "热点分析"]


def test_history_content_to_history(settings):
    """历史典故内容 → 行测/常识判断/历史。"""
    assert classify(settings, "成语与历史人物", "因势利导对应孙膑，约法三章对应刘邦") == ["行测", "常识判断", "历史"]
    assert classify(settings, "春秋战国典故") == ["行测", "常识判断", "历史"]
