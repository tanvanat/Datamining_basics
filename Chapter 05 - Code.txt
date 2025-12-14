import requests
from lxml import html
import re
import json
import csv

rese = requests.get('https://books.toscrape.com/catalogue/a-light-in-the-attic_1000/index.html', headers = {'User-Agent':'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36 Edg/124.0.0.0'})

tree = html.fromstring(html=rese.text)

product_main = tree.xpath("//div[@id='content_inner']/article/div[1]/div[2]")[0]
'''
title = tree.xpath("//div[@id='content_inner']/article/div[1]/div[2]/h1/text()")[0]
price = tree.xpath("//div[@id='content_inner']/article/div[1]/div[2]/p[1]/text()")[0]
availability = tree.xpath("//div[@id='content_inner']/article/div[1]/div[2]/p[2]/text()")[1].strip()
#availability = tree.xpath("//div[contains(@class,'col-sm-6 product_main')]/p[2]/text()")[1].strip()
description = tree.xpath("//div[@id='content_inner']/article/p/text()")[0]
'''
title = product_main.xpath(".//h1/text()")[0]
price = product_main.xpath(".//p[1]/text()")[0]
availability = product_main.xpath(".//p[2]/text()")[1].strip()
#availability = tree.xpath("//div[contains(@class,'col-sm-6 product_main')]/p[2]/text()")[1].strip()
description = tree.xpath("//div[@id='content_inner']/article/p/text()")[0]

in_stock = re.compile(r"\d+").findall(availability)[0]

book_information = {
    'title': title,
    'price': price,
    'in_stock': in_stock,
    'description': description
}

def write_to_json(filename, data):
    f = open(filename, 'w')
    f.write(json.dumps(data))
    f.close

def write_to_csv(filename, data):
    headers = ['title', 'price', 'in_stock', 'description']
    with open(filename, 'w') as f:
        writer = csv.DictWriter(f, headers)
        writer.writeheader()
        writer.writerow(data)
    
print(book_information)
write_to_json('book_information.json', book_information)
write_to_csv('book_information.csv', book_information)