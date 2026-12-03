import requests, json
p = {"appid": 3241660, "filter": 1, "languages": ["english"], "review_type": 0,
     "purchase_type": 1, "num_per_page": 5, "cursor": "*"}
r = requests.get("https://api.steampowered.com/IUserReviewsService/GetAppReviews/v1/",
                 params={"input_json": json.dumps(p)}, timeout=30)
print(r.status_code, r.headers.get("content-type"))
print(r.text[:300])
