
from typing import List

from langfuse import get_client
from langfuse.api import Dataset


langfuse = get_client()

def get_all_datasets():
    """获取所有的dataset数据集分类（不是数据集里面的每一项）"""
    page = 1
    datasets: List[Dataset] = []
    while True:
        result = langfuse.api.datasets.list(page=page, limit=100)
        datasets.extend(result.data)
        if page >= result.meta.total_pages:
            break
        page += 1

    return datasets


def get_items(dataset_name: str):
    """获取数据集里面每一项"""
    dataset_list = langfuse.get_dataset(dataset_name)

    return dataset_list.items


if __name__ == "__main__":
    # result = get_all_datasets()
    # print(result)
    result = get_items("评估测试")
    print(result)

