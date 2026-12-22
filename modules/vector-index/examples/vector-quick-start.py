# tag::connect[]
from datetime import timedelta

from couchbase.auth import PasswordAuthenticator
from couchbase.cluster import Cluster
from couchbase.options import ClusterOptions, QueryOptions

# Replace these values with your cluster's connection string and your cluster access credentials.
connection_string = "couchbases://your-cluster-endpoint.cloud.couchbase.com"
username = "username"
password = "password"

options = ClusterOptions(PasswordAuthenticator(username, password))
options.apply_profile("wan_development")
cluster = Cluster.connect(connection_string, options)
cluster.wait_until_ready(timedelta(seconds=30))

scope = cluster.bucket("color-vector-sample").scope("color")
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
