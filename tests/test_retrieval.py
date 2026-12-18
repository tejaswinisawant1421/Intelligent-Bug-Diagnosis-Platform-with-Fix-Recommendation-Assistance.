
import pytest

from rag import retrieval


# =========================================================
# MOCK MODEL
# =========================================================

class FakeModel:

    def __init__(self, embedding=None):
        self.embedding = embedding or [0.1, 0.2, 0.3]
        self.encoded_queries = []

    def encode(self, query, convert_to_numpy=False):
        self.encoded_queries.append({
            "query": query,
            "convert_to_numpy": convert_to_numpy
        })

        return FakeEmbedding(self.embedding)


class FakeEmbedding:

    def __init__(self, values):
        self.values = values

    def tolist(self):
        return self.values


# =========================================================
# MOCK CHROMADB COLLECTION
# =========================================================

class FakeCollection:

    def __init__(self, count=10, results=None):
        self.total_count = count
        self.results = results or {}
        self.query_calls = []

    def count(self):
        return self.total_count

    def query(self, **kwargs):
        self.query_calls.append(kwargs)
        return self.results


# =========================================================
# MOCK CHROMADB CLIENT
# =========================================================

class FakeClient:

    def __init__(self, collection):
        self.collection = collection
        self.requested_collection = []

    def get_collection(self, name):
        self.requested_collection.append(name)
        return self.collection


# =========================================================
# SAMPLE CHROMADB RESULTS
# =========================================================

def make_results(records):

    return {
        "ids": [[f"chunk_{index}" for index in range(len(records))]],

        "documents": [[
            record["document"] for record in records
        ]],

        "metadatas": [[
            {
                "bug_id": record["bug_id"],
                "severity": record["severity"],
                "status": record["status"],
                "source": record["source"],
                "section": record["section"]
            }
            for record in records
        ]],

        "distances": [[
            record["distance"] for record in records
        ]]
    }


def sample_record(
    bug_id="BUG-001",
    document="Database connection failure",
    severity="High",
    status="Open",
    source="Eclipse",
    section="Description",
    distance=0.25
):

    return {
        "bug_id": bug_id,
        "document": document,
        "severity": severity,
        "status": status,
        "source": source,
        "section": section,
        "distance": distance
    }


# =========================================================
# FIXTURE: PATCH MODEL AND CHROMADB
# =========================================================

@pytest.fixture
def setup_retrieval(monkeypatch):

    def setup(
        records=None,
        total_count=10,
        embedding=None
    ):

        model = FakeModel(embedding)

        collection = FakeCollection(
            count=total_count,
            results=make_results(records or [])
        )

        client = FakeClient(collection)

        monkeypatch.setattr(
            retrieval,
            "load_model",
            lambda: model
        )

        monkeypatch.setattr(
            retrieval.chromadb,
            "PersistentClient",
            lambda path: client
        )

        return model, collection, client

    return setup


# =========================================================
# 1. INPUT VALIDATION TESTS
# =========================================================

class TestRetrievalInput:

    def test_empty_query_returns_empty_list(self, setup_retrieval):
        model, collection, client = setup_retrieval()

        result = retrieval.retrieve_similar_bugs("")

        assert result == []
        assert model.encoded_queries == []
        assert collection.query_calls == []

    def test_none_query_returns_empty_list(self, setup_retrieval):
        model, collection, client = setup_retrieval()

        result = retrieval.retrieve_similar_bugs(None)

        assert result == []
        assert model.encoded_queries == []
        assert collection.query_calls == []

    def test_whitespace_query_returns_empty_list(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval()

        result = retrieval.retrieve_similar_bugs("   ")

        assert result == []
        assert model.encoded_queries == []
        assert collection.query_calls == []


# =========================================================
# 2. MODEL ENCODING TESTS
# =========================================================

class TestModelEncoding:

    def test_query_is_encoded(self, setup_retrieval):
        model, collection, client = setup_retrieval(
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs("Database failure")

        assert len(model.encoded_queries) == 1
        assert model.encoded_queries[0]["query"] == "Database failure"

    def test_encoding_uses_numpy_output(self, setup_retrieval):
        model, collection, client = setup_retrieval(
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs("Database failure")

        assert model.encoded_queries[0]["convert_to_numpy"] is True

    def test_embedding_is_converted_to_list(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            records=[sample_record()],
            embedding=[0.5, 0.6, 0.7]
        )

        retrieval.retrieve_similar_bugs("Database failure")

        query_arguments = collection.query_calls[0]

        assert query_arguments["query_embeddings"] == [
            [0.5, 0.6, 0.7]
        ]


# =========================================================
# 3. CHROMADB CONNECTION TESTS
# =========================================================

class TestChromaDBConnection:

    def test_persistent_client_uses_configured_database_path(
        self, setup_retrieval, monkeypatch
    ):
        model, collection, client = setup_retrieval(
            records=[sample_record()]
        )

        requested_paths = []

        def fake_client(path):
            requested_paths.append(path)
            return client

        monkeypatch.setattr(
            retrieval.chromadb,
            "PersistentClient",
            fake_client
        )

        retrieval.retrieve_similar_bugs("Database failure")

        assert requested_paths == [str(retrieval.DB_DIR)]

    def test_correct_collection_is_requested(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs("Database failure")

        assert client.requested_collection == [
            retrieval.COLLECTION_NAME
        ]

    def test_empty_collection_returns_empty_list(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            total_count=0
        )

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert result == []
        assert model.encoded_queries == []
        assert collection.query_calls == []


# =========================================================
# 4. CHROMADB QUERY TESTS
# =========================================================

class TestChromaDBQuery:

    def test_collection_query_is_called(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs("Database failure")

        assert len(collection.query_calls) == 1

    def test_query_uses_documents_metadatas_and_distances(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs("Database failure")

        assert collection.query_calls[0]["include"] == [
            "documents",
            "metadatas",
            "distances"
        ]

    def test_default_top_k_requests_eighteen_results(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            total_count=100,
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs("Database failure")

        assert collection.query_calls[0]["n_results"] == 18

    def test_custom_top_k_controls_requested_results(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            total_count=100,
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs(
            "Database failure",
            top_k=5
        )

        assert collection.query_calls[0]["n_results"] == 30


        assert collection.query_calls[0]["n_results"] == 30

    def test_requested_results_do_not_exceed_collection_count(
        self, setup_retrieval
    ):
        model, collection, client = setup_retrieval(
            total_count=4,
            records=[sample_record()]
        )

        retrieval.retrieve_similar_bugs(
            "Database failure",
            top_k=5
        )

        assert collection.query_calls[0]["n_results"] == 4


# =========================================================
# 5. RETRIEVED RESULT TESTS
# =========================================================

class TestRetrievedResults:

    def test_single_bug_is_returned(self, setup_retrieval):
        record = sample_record()

        setup_retrieval(records=[record])

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert len(result) == 1
        assert result[0]["bug_id"] == "BUG-001"

    def test_result_contains_expected_fields(
        self, setup_retrieval
    ):
        setup_retrieval(
            records=[sample_record()]
        )

        result = retrieval.retrieve_similar_bugs("Database failure")

        expected_fields = {
            "bug_id",
            "document",
            "severity",
            "status",
            "source",
            "section",
            "distance"
        }

        assert set(result[0].keys()) == expected_fields

    def test_document_is_returned_correctly(
        self, setup_retrieval
    ):
        document = "Database connection timeout occurred."

        setup_retrieval(
            records=[sample_record(document=document)]
        )

        result = retrieval.retrieve_similar_bugs("Database timeout")

        assert result[0]["document"] == document

    def test_metadata_fields_are_returned_correctly(
        self, setup_retrieval
    ):
        setup_retrieval(
            records=[
                sample_record(
                    bug_id="BUG-100",
                    severity="Critical",
                    status="Resolved",
                    source="Mozilla",
                    section="Resolution"
                )
            ]
        )

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert result[0]["bug_id"] == "BUG-100"
        assert result[0]["severity"] == "Critical"
        assert result[0]["status"] == "Resolved"
        assert result[0]["source"] == "Mozilla"
        assert result[0]["section"] == "Resolution"

    def test_distance_is_converted_to_float(
        self, setup_retrieval
    ):
        setup_retrieval(
            records=[sample_record(distance=1)]
        )

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert result[0]["distance"] == 1.0
        assert isinstance(result[0]["distance"], float)

    def test_no_retrieved_chunks_returns_empty_list(
        self, setup_retrieval
    ):
        setup_retrieval(records=[])

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert result == []


# =========================================================
# 6. DUPLICATE CHUNK FILTERING TESTS
# =========================================================

class TestDuplicateChunkFiltering:

    def test_duplicate_bug_chunks_are_combined(
        self, setup_retrieval
    ):
        records = [
            sample_record(
                bug_id="BUG-001",
                document="First chunk",
                distance=0.40
            ),
            sample_record(
                bug_id="BUG-001",
                document="Second chunk",
                distance=0.20
            )
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert len(result) == 1
        assert result[0]["bug_id"] == "BUG-001"

    def test_closest_chunk_is_kept_for_duplicate_bug(
        self, setup_retrieval
    ):
        records = [
            sample_record(
                bug_id="BUG-001",
                document="Less relevant chunk",
                distance=0.40
            ),
            sample_record(
                bug_id="BUG-001",
                document="Most relevant chunk",
                distance=0.10
            )
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert result[0]["document"] == "Most relevant chunk"
        assert result[0]["distance"] == 0.10

    def test_different_bug_ids_are_preserved(
        self, setup_retrieval
    ):
        records = [
            sample_record(bug_id="BUG-001"),
            sample_record(
                bug_id="BUG-002",
                document="Authentication failure",
                distance=0.30
            )
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs("Application failure")

        assert len(result) == 2

        bug_ids = {item["bug_id"] for item in result}

        assert bug_ids == {"BUG-001", "BUG-002"}

    def test_duplicate_chunks_keep_lowest_distance(
        self, setup_retrieval
    ):
        records = [
            sample_record(bug_id="BUG-001", distance=0.60),
            sample_record(bug_id="BUG-001", distance=0.40),
            sample_record(bug_id="BUG-001", distance=0.20)
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs("Database failure")

        assert len(result) == 1
        assert result[0]["distance"] == 0.20


# =========================================================
# 7. RESULT RANKING TESTS
# =========================================================

class TestResultRanking:

    def test_results_are_sorted_by_distance(
        self, setup_retrieval
    ):
        records = [
            sample_record(bug_id="BUG-001", distance=0.70),
            sample_record(bug_id="BUG-002", distance=0.20),
            sample_record(bug_id="BUG-003", distance=0.40)
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs("Application failure")

        distances = [item["distance"] for item in result]

        assert distances == [0.20, 0.40, 0.70]

    def test_closest_bug_is_returned_first(
        self, setup_retrieval
    ):
        records = [
            sample_record(bug_id="BUG-001", distance=0.80),
            sample_record(bug_id="BUG-002", distance=0.10)
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs("Application failure")

        assert result[0]["bug_id"] == "BUG-002"

    def test_results_are_limited_to_top_k(
        self, setup_retrieval
    ):
        records = [
            sample_record(bug_id=f"BUG-{index}", distance=index / 10)
            for index in range(1, 7)
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs(
            "Application failure",
            top_k=3
        )

        assert len(result) == 3

    def test_default_top_k_returns_at_most_three_bugs(
        self, setup_retrieval
    ):
        records = [
            sample_record(bug_id=f"BUG-{index}", distance=index / 10)
            for index in range(1, 7)
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs("Application failure")

        assert len(result) == 3

    def test_top_k_returns_unique_bug_ids(
        self, setup_retrieval
    ):
        records = [
            sample_record(bug_id="BUG-001", distance=0.10),
            sample_record(bug_id="BUG-001", distance=0.20),
            sample_record(bug_id="BUG-002", distance=0.30),
            sample_record(bug_id="BUG-003", distance=0.40)
        ]

        setup_retrieval(records=records)

        result = retrieval.retrieve_similar_bugs(
            "Application failure",
            top_k=3
        )

        bug_ids = [item["bug_id"] for item in result]

        assert len(bug_ids) == len(set(bug_ids))
        assert len(result) == 3
