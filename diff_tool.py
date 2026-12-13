"""두 텍스트를 줄 단위로 비교하는 간단한 diff (보너스 과제).

difflib 을 쓰지 않고 최장 공통 부분 수열(LCS)을 동적 계획법으로 직접 구한다.
"""


def diff_lines(old_lines, new_lines):
    """두 줄 목록을 비교해 (기호, 줄) 목록을 돌려준다.

    기호: ' ' 공통 줄, '-' old 에만 있는 줄(삭제), '+' new 에만 있는 줄(추가)

    1. table[i][j] = old 의 i번째 줄 이후와 new 의 j번째 줄 이후의 LCS 길이
    2. 표를 앞에서부터 따라가며 공통/삭제/추가를 결정한다.

    시간복잡도: O(n * m) (n, m = 두 파일의 줄 수)
    """
    n, m = len(old_lines), len(new_lines)
    table = [[0] * (m + 1) for _ in range(n + 1)]

    for i in range(n - 1, -1, -1):
        for j in range(m - 1, -1, -1):
            if old_lines[i] == new_lines[j]:
                table[i][j] = table[i + 1][j + 1] + 1
            elif table[i + 1][j] >= table[i][j + 1]:
                table[i][j] = table[i + 1][j]
            else:
                table[i][j] = table[i][j + 1]

    result = []
    i, j = 0, 0
    while i < n and j < m:
        if old_lines[i] == new_lines[j]:
            result.append((" ", old_lines[i]))
            i += 1
            j += 1
        elif table[i + 1][j] >= table[i][j + 1]:
            result.append(("-", old_lines[i]))
            i += 1
        else:
            result.append(("+", new_lines[j]))
            j += 1
    while i < n:
        result.append(("-", old_lines[i]))
        i += 1
    while j < m:
        result.append(("+", new_lines[j]))
        j += 1
    return result


def read_lines(path):
    """텍스트 파일을 읽어 줄 목록(줄바꿈 문자 제외)으로 돌려준다."""
    with open(path, "r", encoding="utf-8") as file:
        return file.read().splitlines()
