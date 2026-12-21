"""기능 · 테스트 ID 검사 도우미 — notes/FEATURE_MAP.md와 테스트 주석의 ID가 어긋나지 않게 지킨다.

테스트 파일이 아니라 도우미다(test_*.py가 아니라서 테스트로 돌지 않는다).
"""

import ast
import re
from pathlib import Path

APP = Path(__file__).resolve().parents[2]
MAP_FILE = APP / "notes" / "FEATURE_MAP.md"

DOMAINS = "CATALOG|PRICING|PICKUP|COMMON"
FEATURE_ID = re.compile(rf"F-({DOMAINS})-(\d{{3}})")
TEST_ID = re.compile(rf"T-({DOMAINS})-(\d{{3}})-(FUNC|REG|INT|PERF)-(\d{{3}})")
ID_LIKE = re.compile(r"\b[FT]-[A-Z]+-\d[\w-]*")  # 주석에서 ID처럼 보이는 토막(형식이 틀려도 잡는다)


def read_map():
    """매핑 표의 행을 읽는다.

    [{"feature": "F-…", "tests": [(테스트 ID, 라벨)], "raw_tests": 셀 글자}]
    """
    rows = []
    in_table = False
    for line in MAP_FILE.read_text(encoding="utf-8").splitlines():
        if line.startswith("## "):
            in_table = line.startswith("## 매핑 표")
            continue
        if not in_table or not line.startswith("|"):
            continue
        cells = [c.strip() for c in line.strip().strip("|").split("|")]
        if len(cells) < 5 or cells[0] == "기능 ID" or set(cells[0]) <= {"-", " "}:
            continue
        tests = []
        for part in cells[3].split(" · "):
            part = part.strip()
            if not part:
                continue
            test_id, _, label = part.partition("→")
            tests.append((test_id.strip(), label.strip()))
        rows.append({"feature": cells[0], "tests": tests})
    return rows


def _comment_above(lines, node):
    """def 바로 위에 붙은 주석 줄들(데코레이터 위까지)."""
    first = min([node.lineno] + [d.lineno for d in node.decorator_list])
    found = []
    i = first - 2  # 0부터 센 def 윗줄
    while i >= 0 and lines[i].strip().startswith("#"):
        found.append(lines[i].strip())
        i -= 1
    return "\n".join(reversed(found))


def read_test_comments(app):
    """{(모듈, 테스트 이름): (파일:줄, 주석 안의 ID 목록)} — 주석이 있는 테스트만."""
    result = {}
    for file in sorted((APP / app / "tests").glob("test_*.py")):
        text = file.read_text(encoding="utf-8")
        lines = text.splitlines()
        for node in ast.walk(ast.parse(text)):
            if isinstance(node, ast.FunctionDef) and node.name.startswith("test_"):
                ids = ID_LIKE.findall(_comment_above(lines, node))
                if ids:
                    result[(file.stem, node.name)] = (f"{file.name}:{node.lineno}", ids)
    return result


def _split_label(label):
    """catalog.tests.test_1_features.Class.test_x → (앱, 모듈, 테스트 이름). 모양이 틀리면 None."""
    parts = label.split(".")
    if len(parts) < 4 or parts[1] != "tests":
        return None
    return parts[0], parts[2], parts[-1]


def _function_exists(app, module, name):
    file = APP / app / "tests" / f"{module}.py"
    if not file.exists():
        return False
    tree = ast.parse(file.read_text(encoding="utf-8"))
    return any(isinstance(n, ast.FunctionDef) and n.name == name for n in ast.walk(tree))


def problems(app):
    """어긋난 곳을 사람 말 목록으로 돌려준다. 비어 있으면 어긋남이 없다."""
    found = []
    rows = read_map()

    # 1. 형식 · 001보다 작은 번호  2. 중복  3. 기능 번호 일치
    seen_features = {}
    seen_tests = {}
    owner = {}  # (모듈, 테스트 이름) → (기능 ID, 테스트 ID)
    for row in rows:
        feature = row["feature"]
        f_match = FEATURE_ID.fullmatch(feature)
        if not f_match:
            found.append(f"매핑의 기능 ID 형식이 틀리다: {feature}")
        elif int(f_match.group(2)) < 1:
            found.append(f"매핑의 기능 ID 번호는 001부터다: {feature}")
        if feature in seen_features:
            found.append(f"매핑에 기능 ID가 두 번 나온다: {feature}")
        seen_features[feature] = True

        for test_id, label in row["tests"]:
            t_match = TEST_ID.fullmatch(test_id)
            if not t_match:
                found.append(f"매핑의 테스트 ID 형식이 틀리다: {test_id} ({feature} 줄)")
            else:
                if int(t_match.group(2)) < 1 or int(t_match.group(4)) < 1:
                    found.append(f"매핑의 테스트 ID 번호는 001부터다: {test_id}")
                if f_match and (t_match.group(1), t_match.group(2)) != (f_match.group(1), f_match.group(2)):
                    found.append(f"테스트 ID {test_id}의 영역 · 기능 번호가 그 줄의 기능 ID {feature}와 다르다")
            if test_id in seen_tests:
                found.append(f"매핑에 테스트 ID가 두 번 나온다: {test_id}")
            seen_tests[test_id] = True

            # 4. 라벨이 가리키는 테스트 함수
            parts = _split_label(label)
            if not parts:
                found.append(f"{test_id}의 라벨 모양이 틀리다(앱.tests.모듈.클래스.테스트 이름): {label}")
                continue
            label_app, module, name = parts
            if label_app == app:
                if not _function_exists(app, module, name):
                    found.append(f"{test_id}의 라벨이 가리키는 테스트가 없다: {label}")
            owner[(module, name)] = (feature, test_id)

    # 5. 테스트 주석의 ID
    seen_comment_ids = {}
    for (module, name), (where, ids) in read_test_comments(app).items():
        for found_id in ids:
            if not (FEATURE_ID.fullmatch(found_id) or TEST_ID.fullmatch(found_id)):
                found.append(f"{where} {name}: 주석의 ID 형식이 틀리다: {found_id}")
                continue
            if found_id.startswith("T-"):
                if found_id in seen_comment_ids:
                    found.append(f"테스트 주석에 테스트 ID가 두 번 나온다: {found_id} ({where}, {seen_comment_ids[found_id]})")
                seen_comment_ids[found_id] = where
        if (module, name) not in owner:
            found.append(f"{where} {name}: 주석에 ID가 있는데 매핑에 이 테스트가 없다({', '.join(ids)})")
            continue
        feature, test_id = owner[(module, name)]
        for found_id in ids:
            expected = feature if found_id.startswith("F-") else test_id
            if found_id != expected:
                found.append(f"{where} {name}: 주석의 {found_id}이(가) 매핑의 {expected}와 다르다")
    return found
