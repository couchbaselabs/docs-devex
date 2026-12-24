from couchbase.auth import PasswordAuthenticator
from couchbase.cluster import Cluster
from couchbase.options import ClusterOptions, SearchOptions
from couchbase.search import MatchQuery, SearchRequest
from couchbase.search_scoring import ReciprocalRankFusion
from couchbase.vector_search import VectorQuery, VectorSearch

cluster = Cluster.connect(
    "couchbase://localhost",
    ClusterOptions(PasswordAuthenticator("user", "pass"))
)

# Replace this value with the vector embedding for your search text.
# The vector must have the same dimension as the vectors in your Search index.
user_vec = [0.1, 0.2, 0.3]

# Set boost on each query to give it a weight in the final score
query = MatchQuery("wireless headphones", field="description", boost=0.6)
knn = VectorQuery("emb", user_vec, num_candidates=200, boost=0.4)

request = SearchRequest.create(query).with_vector_search(
    VectorSearch.from_vector_query(knn)
)

# --- RRF (Reciprocal Rank Fusion) ---
result = cluster.search(
    "products_idx",
    request,
    SearchOptions(
        limit=20,
        fields=["id", "title", "brand"],
        scoring=ReciprocalRankFusion(rank_constant=60, window_size=200)
    )
)

# The SDK runs the search when you read the rows
for row in result.rows():
    print(row.id, row.score, row.fields)
