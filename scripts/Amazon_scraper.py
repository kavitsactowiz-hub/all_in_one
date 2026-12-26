from curl_cffi import requests
from parsel import Selector
from urllib.parse import urljoin
import json
BASE_URL = "https://www.amazon.in/"

def clean_price(value):
    if value:
        return value.replace(",", "").replace("₹", "").strip()
    return None

def get_search_result(search_value):
    headers = {
        'Referer': 'https://www.amazon.in/',
        'Upgrade-Insecure-Requests': '1',
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/159.0.0.0 Safari/537.36',
        'device-memory': '16',
        'downlink': '10',
        'dpr': '1.5',
        'ect': '4g',
        'rtt': '100',
        'sec-ch-device-memory': '16',
        'sec-ch-dpr': '1.5',
        'sec-ch-ua': '"Google Chrome";v="159", "Not/A)Brand";v="8", "Chromium";v="159"',
        'sec-ch-ua-full-version-list': '"Google Chrome";v="159.0.8154.113", "Not/A)Brand";v="8.0.0.0", "Chromium";v="159.0.8154.113"',
        'sec-ch-ua-mobile': '?0',
        'sec-ch-ua-platform': '"Windows"',
        'sec-ch-ua-platform-version': '"19.0.0"',
        'sec-ch-viewport-width': '1280',
        'viewport-width': '1280',
    }
    params = {
        'url': 'search-alias=aps',
        'field-keywords': f'{search_value}',
        # 'crid': '34DJEJ6ID6L6M',
        'sprefix': f'{search_value}',
    }

    response = requests.get('https://www.amazon.in/s/ref=nb_sb_noss_2', params=params, headers=headers, impersonate="chrome120")
    print(response.status_code)
    if response.status_code == 200:
      selector = Selector(response.text)
      BASE_IMAGE_ULR = "https://m.media-amazon.com/"
      products=[]
      for each_product in selector.xpath('//span[@data-component-type="s-search-results"]//div[contains(@class,"s-main-slot")]/div[@role="listitem"]'):
          image = urljoin(BASE_IMAGE_ULR,each_product.xpath('.//div[contains(@class,"a-section")]//img[@class="s-image"]/@srcset').get())
          brand = each_product.xpath('.//div[contains(@class,"a-section")]//div[@data-cy="title-recipe"]/div[@class="a-row"]//h2//text()').get()
          product_name = each_product.xpath('.//div[contains(@class,"a-section")]//div[@data-cy="title-recipe"]//a/h2//text()').get()
          product_link = urljoin(BASE_URL,each_product.xpath('.//div[contains(@class,"a-section")]//div[@data-cy="title-recipe"]//h2/parent::a/@href').get())
          price = clean_price(
              each_product.xpath(
                  './/div[@data-cy="price-recipe"]//span[@class="a-price-whole"]//text()'
              ).get()
          )

          mrp = clean_price(
              each_product.xpath(
                  './/div[@data-cy="price-recipe"]//div[contains(@aria-hidden,"M.R.P")]//span[@aria-hidden="true"]//text()'
              ).get()
          )
          discount = each_product.xpath(
              './/div[@data-cy="price-recipe"]//div[@class="a-row"]//span[@class="a-letter-space"]/following-sibling::span/text()'
          ).get()

          discount = discount.replace("(", "").replace(")", "").replace("% off", "").strip() if discount else None
          offers = each_product.xpath('.//div[@data-cy="price-recipe"]//span[@data-component-type="s-truncate"]//span[@aria-hidden="true"]/preceding-sibling::span//text()').get()
          product_images = {}
          for each_image in image.split(","):
              product_images[each_image.split()[-1]]= each_image.split()[0]

          colors=[]
          for each_color in each_product.xpath('.//div[contains(@class,"a-section")]//div[contains(@class,"s-color-swatch-outer-circle")]'):
              color_code = each_color.xpath('.//a//span/@style').get()
              if color_code:
                  color_code = color_code.split(":")[-1].strip().replace("#","")
              colors.append({
                  "color_name":each_color.xpath('.//a/@aria-label').get(),
                  "product_link":urljoin(BASE_URL,each_color.xpath('.//a/@href').get()),
                  "color_code":color_code
              })
          products.append({
             "product_image":product_images,
             "brand":brand,
             "product_name":product_name,
             "product_link":product_link,
             "price":price,
             "mrp":mrp,
             "discount":discount,
             "offers":offers,
             "colors":colors
         })
      return products
    else:
        return []

# print(json.dumps(get_search_result("Water bottle")))