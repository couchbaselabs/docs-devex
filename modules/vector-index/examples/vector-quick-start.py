# tag::connect[]
from datetime import timedelta

from couchbase.auth import PasswordAuthenticator
from couchbase.cluster import Cluster
from couchbase.options import ClusterOptions, QueryOptions

# Replace these values with your cluster's address and your username and password.
connection_string = "couchbase://localhost"
username = "Administrator"
password = "password"

auth = PasswordAuthenticator(username, password)
cluster = Cluster.connect(connection_string, ClusterOptions(auth))
cluster.wait_until_ready(timedelta(seconds=10))

scope = cluster.bucket("vector-sample").scope("color")
# end::connect[]

# tag::get-question-vector[]
question = scope.collection("rgb-questions").get("#87CEEB").content_as[dict]
question_vector = question["couchbase_search_query"]["knn"][0]["vector"]
# end::get-question-vector[]

# tag::vector-query[]
statement = """
    SELECT b.color
    FROM rgb AS b
    ORDER BY APPROX_VECTOR_DISTANCE(b.embedding_vector_dot, $question_vector, "l2", 4)
    LIMIT 3
"""
result = scope.query(
    statement, QueryOptions(named_parameters={"question_vector": question_vector})
)

for row in result.rows():
    print(row["color"])
# end::vector-query[]
