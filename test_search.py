from tools.search import web_search

results = web_search("Nike Run Club beginner running plan")
for r in results:
    print(r["title"], "->", r["url"])
    print(r["content"][:150], "\n")