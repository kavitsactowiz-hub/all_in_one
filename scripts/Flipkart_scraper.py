from curl_cffi import requests
from parsel import Selector
from urllib.parse import urljoin
import json


BASE_URL ="https://www.flipkart.com/"
def get_search_result(search_value):
    headers = {
        'accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/jxl,image/avif,image/webp,image/apng,*/*;q=0.8,application/signed-exchange;v=b3;q=0.7',
        'accept-language': 'en-US,en;q=0.9',
        'cache-control': 'no-cache',
        'pragma': 'no-cache',
        'priority': 'u=0, i',
        'referer': 'https://www.flipkart.com/',
        'sec-ch-ua': '"Google Chrome";v="159", "Not/A)Brand";v="8", "Chromium";v="159"',
        'sec-ch-ua-arch': '"x86"',
        'sec-ch-ua-full-version': '"159.0.8154.113"',
        'sec-ch-ua-full-version-list': '"Google Chrome";v="159.0.8154.113", "Not/A)Brand";v="8.0.0.0", "Chromium";v="159.0.8154.113"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-model': '""',
        'sec-ch-ua-platform': '"Windows"',
        'sec-ch-ua-platform-version': '"19.0.0"',
        'sec-fetch-dest': 'document',
        'sec-fetch-mode': 'navigate',
        'sec-fetch-site': 'same-origin',
        'sec-fetch-user': '?1',
        'upgrade-insecure-requests': '1',
        'user-agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36',
    }

    params = {
        'q': f'{search_value}',
        'otracker': 'search',
        'otracker1': 'search',
        'marketplace': 'FLIPKART',
        'as-show': 'on',
        'as': 'off',
    }

    response = requests.get('https://www.flipkart.com/search', params=params,  headers=headers, impersonate="chrome119")
    print(response.status_code)
    if response.status_code == 200:
       selector = Selector(response.text)
       json_ = selector.xpath("//script[contains(text(),'abExperiments')]//text()").get()
       json_data = json_.replace("window.__INITIAL_STATE__ =","").replace(";","")
       product_list=[]
       for item in json.loads(json_data).get("pageDataV4",{}).get("page",{}).get("data",{}).get("10003",[]):
           if item.get("widget",{}).get("type","") != "PRODUCT_SUMMARY":
               continue

           base_product_ = item.get("widget",{}).get("data",{}).get("products",[])[0].get("productInfo",{}).get("value",{})
           product_url = urljoin(BASE_URL,base_product_.get("baseUrl"))
           images =[]
           for each_image in base_product_.get("media",{}).get("images",[]):
               images.append(each_image.get("url").replace("{@width}/{@height}","1024/1024").replace("?q={@quality}",""))

           base_price = base_product_.get("pricing",{}).get("prices")
           price = base_price[0].get("value") if len(base_price) == 1 else base_price[1].get("value")
           mrp =  base_price[0].get("value")
           discount = base_product_.get("pricing",{}).get("totalDiscount")
           product_name = base_product_.get("titles",{}).get("title")

           product_list.append({
               "product_name":product_name,
               "product_url":product_url,
               "price":price,
               "mrp":mrp,
               "discount":discount,
               "images":images
           })

       return product_list
    else:
       return []

# print(json.dumps(get_search_result("glinder")))