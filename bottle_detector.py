from icrawler.builtin import BingImageCrawler

crawler = BingImageCrawler(storage={'root_dir': 'bottle_images_bing'})
crawler.crawl(keyword='water bottle', max_num=200)
