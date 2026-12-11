import json
import unittest
from inspect_retailer_har import inspect

def entry(url,body,method="GET",status=200):
    return {"request":{"url":url,"method":method,"headers":[{"name":"Authorization","value":"PRIVATE_TOKEN"}],"cookies":[{"name":"session","value":"PRIVATE_COOKIE"}]},"response":{"status":status,"content":{"mimeType":"application/json","text":json.dumps(body)}}}

class InspectHARTest(unittest.TestCase):
    def test_catalogue_fields_only(self):
        data={"items":[{"sku":"1234","name":"Fixture only","numeric_price":1.25,"image_url":"https://cdn.hiperdino.es/test.jpg","customer_email":"private@example.invalid","token":"PRIVATE_TOKEN"}],"store_code":"c9504","postcode":"35010"}
        har={"log":{"entries":[entry("https://www.hiperdino.es/rest/c9504/app/V1/catalog/categories/15?page=1&token=PRIVATE_TOKEN",data),entry("https://www.hiperdino.es/rest/c9504/app/V1/cart/items",data),entry("https://www.hiperdino.es/rest/c9504/app/V1/catalog/categories/15",data,"POST"),entry("https://evil.example/rest/c9504/app/V1/catalog/categories/15",data)]}}
        result=inspect(har,"hiperdino")
        self.assertEqual(len(result["routes"]),1)
        route=result["routes"][0]
        self.assertEqual(route["products_detected"],1)
        self.assertEqual(route["sample_products"][0]["numeric_price"],1.25)
        self.assertEqual(route["query"],{"page":"1"})
        serialized=json.dumps(result)
        for secret in ("PRIVATE_TOKEN","PRIVATE_COOKIE","private@example.invalid"):
            self.assertNotIn(secret,serialized)

    def test_spar_and_blocked_response(self):
        data={"log":{"entries":[entry("https://www.spargrancanariaonline.es/products/bebidas/006",{},status=403)]}}
        route=inspect(data,"spar-gc")["routes"][0]
        self.assertEqual(route["status"],403)
        self.assertNotIn("sample_products",route)
