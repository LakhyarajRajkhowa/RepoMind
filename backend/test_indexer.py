
from app.intelligence.repository_indexer import RepositoryIndexer

repository_path = r"C:\Users\llakh\Desktop\Projects\Lengine"

indexer = RepositoryIndexer()

symbols = indexer.index_repository(repository_path)

print(f"\nTotal symbols extracted: {len(symbols)}")

for symbol in symbols[:20]:
    print(symbol)
