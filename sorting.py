"""직접 구현한 정렬 알고리즘 모음.

과제 제약에 따라 sorted(), list.sort() 같은 표준 정렬 API는 쓰지 않는다.
두 함수 모두 원본 목록을 바꾸지 않고 정렬된 새 목록을 돌려준다.
"""


def merge_sort(items, key=lambda x: x):
    """병합 정렬.

    목록을 반으로 나눠 각각 정렬한 뒤, 두 정렬된 목록을 앞에서부터 비교하며 합친다.

    - 시간복잡도: 평균 O(n log n), 최악 O(n log n)
    - 추가 메모리: O(n)
    - 안정 정렬: 예 (값이 같으면 왼쪽 항목을 먼저 꺼내므로 원래 순서가 유지된다)

    key: 항목에서 비교할 값을 꺼내는 함수. 기준만 바꿔 같은 함수를 재사용한다.
    """
    if len(items) <= 1:
        return list(items)

    mid = len(items) // 2
    left = merge_sort(items[:mid], key)
    right = merge_sort(items[mid:], key)

    merged = []
    i, j = 0, 0
    while i < len(left) and j < len(right):
        # '<=' 이므로 값이 같을 때 왼쪽(원래 앞에 있던 것)이 먼저 나온다 -> 안정성 유지
        if key(left[i]) <= key(right[j]):
            merged.append(left[i])
            i += 1
        else:
            merged.append(right[j])
            j += 1
    merged.extend(left[i:])
    merged.extend(right[j:])
    return merged


def insertion_sort(items, key=lambda x: x):
    """삽입 정렬.

    앞쪽을 '이미 정렬된 구간'으로 보고, 다음 항목을 그 구간의 알맞은 자리에 끼워 넣는다.

    - 시간복잡도: 평균 O(n^2), 최악 O(n^2) (거의 정렬된 입력에서는 O(n)에 가깝다)
    - 추가 메모리: O(1) (여기서는 원본 보존을 위해 복사본을 하나 만든다)
    - 안정 정렬: 예 (자기보다 '큰' 항목만 뒤로 밀고, 같은 값은 건너뛰지 않는다)
    """
    result = list(items)
    for i in range(1, len(result)):
        current = result[i]
        current_key = key(current)
        j = i - 1
        while j >= 0 and key(result[j]) > current_key:
            result[j + 1] = result[j]
            j -= 1
        result[j + 1] = current
    return result
