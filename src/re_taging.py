from src.db import ShopRepository
from src.filter import item_filter

repo = ShopRepository()

all_item = repo.get_all_items()

for item in all_item:

    print('--------------------------------')

    file_name_tag = item_filter(item.file_name)
    item_name = item_filter(item.name)
    old_tag = item.tags

    merged_unique = list(set(file_name_tag + item_name + old_tag))
    print(merged_unique)

    item = item.change_tags(merged_unique)

    res = repo.change_tag(item)
    print(res)

    print('--------------------------------')
