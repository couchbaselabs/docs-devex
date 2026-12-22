# Run with Python SDK 4.x: python kv_bulk_hello_world.py
from couchbase.auth import PasswordAuthenticator
from couchbase.cluster import Cluster

cluster = Cluster.connect(
    "couchbase://localhost",
    authenticator=PasswordAuthenticator("Administrator", "password"))
bucket = cluster.bucket("travel-sample")
users_collection = bucket.scope("tenant_agent_00").collection("users")

# tag::kv-users[]
documents = {
    "user_111": {"id": "user_111", "email": "tom_the_cat@gmail.com"},
    "user_222": {"id": "user_222", "email": "jerry_mouse@gmail.com"},
    "user_333": {"id": "user_333", "email": "mickey_mouse@gmail.com"}
}
# end::kv-users[]

print("[kv-bulk-insert]")
# tag::kv-bulk-insert[]
# Insert some documents in the users collection.
insert_results = users_collection.insert_multi(documents)

# Print each document's CAS metadata to the console.
for key, result in insert_results.results.items():
    print("Inserted Document:", key)
    print("CAS:", result.cas)
# end::kv-bulk-insert[]

print("[kv-bulk-upsert]")
# tag::kv-bulk-upsert[]
# Add new data to the documents.
new_documents = {
    "user_111": {"id": "user_111", "email": "tom@gmail.com"},
    "user_222": {"id": "user_222", "email": "jerry@gmail.com"},
    "user_333": {"id": "user_333", "email": "mickey@gmail.com"}
}

# Upsert the documents in the users collection.
upsert_results = users_collection.upsert_multi(new_documents)

# Print each document's CAS metadata to the console.
for key, result in upsert_results.results.items():
    print("Upserted Document:", key)
    print("CAS:", result.cas)
# end::kv-bulk-upsert[]

print("[kv-bulk-get]")
# tag::kv-bulk-get[]
# Get some documents from the users collection.
get_results = users_collection.get_multi(list(documents))

# Print each document's content to the console.
for key, result in get_results.results.items():
    print("Fetched Document:", key)
    print("Content:", result.content_as[dict])
# end::kv-bulk-get[]

print("[kv-bulk-remove]")
# tag::kv-bulk-remove[]
# Remove some documents from the users collection.
remove_results = users_collection.remove_multi(list(documents))

# Check that every document was removed.
if remove_results.all_ok:
    print("Removed Documents:", ", ".join(remove_results.results))
else:
    for key, exc in remove_results.exceptions.items():
        print("Failed to remove", key, ":", exc)
# end::kv-bulk-remove[]
