"""Vector store for semantic SQL similarity search.

Uses ChromaDB for vector storage and OpenAI text-embedding-3-large for embeddings.
This enables finding similar SQL profiles based on semantic meaning, not just text matching.

Example:
    vector_store = SQLVectorStore()
    vector_store.add_profile(profile)
    similar = vector_store.find_similar_to_profile("PROFILE_RCA_01", top_k=5)
"""

import os
from typing import List, Tuple

import chromadb
from chromadb.config import Settings
from loguru import logger
from openai import OpenAI

from src.domain.datanet import Profile


class SQLVectorStore:
    """Vector store for semantic SQL similarity search.

    This class manages a ChromaDB collection of SQL profiles, using OpenAI
    embeddings to enable semantic similarity search. It can identify that
    different SQL queries implement the same pattern even if they use
    different table names, column names, or slight variations in logic.

    Attributes:
        client: ChromaDB client instance
        collection: ChromaDB collection for SQL profiles
        openai_client: OpenAI client for generating embeddings
    """

    def __init__(self, collection_name: str = "sql_profiles"):
        """Initialize vector store.

        Args:
            collection_name: Name of the ChromaDB collection to use/create
        """
        logger.info(f"Initializing SQLVectorStore with collection: {collection_name}")

        # Initialize ChromaDB with persistence
        self.client = chromadb.Client(
            Settings(
                persist_directory="./data/chromadb",
                anonymized_telemetry=False,
            )
        )

        # Create or get collection
        self.collection = self.client.get_or_create_collection(
            name=collection_name,
            metadata={"description": "SQL profiles for semantic search"},
        )

        # Initialize OpenAI for embeddings
        api_key = os.getenv("OPENAI_API_KEY")
        if not api_key:
            logger.warning(
                "OPENAI_API_KEY not found in environment. "
                "Set this before using the vector store."
            )
        self.openai_client = OpenAI(api_key=api_key)

        logger.info(f"Vector store initialized. Collection has {self.collection.count()} items")

    def _embed_text(self, text: str) -> List[float]:
        """Generate embedding vector using OpenAI text-embedding-3-large.

        Args:
            text: Text to embed (SQL code)

        Returns:
            List of floats representing the embedding vector (3072 dimensions)
        """
        logger.debug(f"Generating embedding for text of length {len(text)}")

        response = self.openai_client.embeddings.create(
            model="text-embedding-3-large", input=text
        )

        embedding = response.data[0].embedding
        logger.debug(f"Generated embedding with {len(embedding)} dimensions")

        return embedding

    def add_profile(self, profile: Profile) -> None:
        """Add SQL profile to vector store.

        Generates an embedding for the SQL code and stores it with metadata
        in ChromaDB. If a profile with the same ID already exists, it will
        be updated.

        Args:
            profile: Profile object containing SQL code and metadata
        """
        logger.info(f"Adding profile {profile.profile_id} ({profile.name}) to vector store")

        # Embed SQL code
        embedding = self._embed_text(profile.sql_code)

        # Store with metadata
        self.collection.upsert(
            ids=[profile.profile_id],
            embeddings=[embedding],
            metadatas=[
                {
                    "profile_id": profile.profile_id,
                    "name": profile.name,
                    "extract_job_id": profile.extract_job_id,
                    "output_tables": ",".join(profile.output_tables),
                }
            ],
            documents=[profile.sql_code],
        )

        logger.info(f"Successfully added {profile.profile_id}")

    def add_profiles_batch(self, profiles: List[Profile]) -> None:
        """Add multiple profiles efficiently.

        Args:
            profiles: List of Profile objects to add
        """
        logger.info(f"Batch adding {len(profiles)} profiles to vector store")

        for profile in profiles:
            self.add_profile(profile)

        logger.info(f"Batch add complete. Collection now has {self.collection.count()} items")

    def find_similar_sqls(
        self, sql_code: str, top_k: int = 5
    ) -> List[Tuple[Profile, float]]:
        """Find similar SQL profiles by semantic similarity.

        Generates an embedding for the input SQL and finds the most similar
        profiles in the vector store based on cosine similarity.

        Args:
            sql_code: SQL code to find similar profiles for
            top_k: Number of similar profiles to return

        Returns:
            List of tuples (Profile, similarity_score) sorted by similarity desc.
            Similarity score is 0-1, where 1 = identical, 0 = completely different.
        """
        logger.info(f"Searching for top {top_k} similar SQLs")

        # Embed query
        query_embedding = self._embed_text(sql_code)

        # Search
        results = self.collection.query(query_embeddings=[query_embedding], n_results=top_k)

        # Convert to Profile objects with scores
        profiles = []
        for i in range(len(results["ids"][0])):
            metadata = results["metadatas"][0][i]
            sql = results["documents"][0][i]
            distance = results["distances"][0][i]

            profile = Profile(
                profile_id=metadata["profile_id"],
                name=metadata["name"],
                sql_code=sql,
                extract_job_id=metadata["extract_job_id"],
                output_tables=metadata["output_tables"].split(","),
            )

            # Convert distance to similarity score (0-1)
            # ChromaDB uses L2 distance, normalize to similarity
            similarity = 1 - (distance / 2)
            profiles.append((profile, similarity))

            logger.debug(f"  Found: {profile.name} (similarity: {similarity:.3f})")

        logger.info(f"Found {len(profiles)} similar profiles")
        return profiles

    def find_similar_to_profile(
        self, profile_id: str, top_k: int = 5
    ) -> List[Tuple[Profile, float]]:
        """Find profiles similar to a specific profile.

        Convenience method that retrieves a profile by ID and finds similar ones.

        Args:
            profile_id: ID of the profile to find similar profiles for
            top_k: Number of similar profiles to return

        Returns:
            List of tuples (Profile, similarity_score) sorted by similarity desc.
            The query profile itself will be first with similarity ~1.0.

        Raises:
            ValueError: If profile_id not found in vector store
        """
        logger.info(f"Finding profiles similar to {profile_id}")

        result = self.collection.get(ids=[profile_id])
        if not result["documents"]:
            raise ValueError(f"Profile {profile_id} not found in vector store")

        sql_code = result["documents"][0]
        return self.find_similar_sqls(sql_code, top_k)

    def get_all_profiles(self) -> List[Profile]:
        """Get all stored profiles.

        Returns:
            List of all Profile objects in the vector store
        """
        logger.info("Retrieving all profiles from vector store")

        results = self.collection.get()

        profiles = []
        for i in range(len(results["ids"])):
            metadata = results["metadatas"][i]
            sql = results["documents"][i]

            profile = Profile(
                profile_id=metadata["profile_id"],
                name=metadata["name"],
                sql_code=sql,
                extract_job_id=metadata["extract_job_id"],
                output_tables=metadata["output_tables"].split(","),
            )
            profiles.append(profile)

        logger.info(f"Retrieved {len(profiles)} profiles")
        return profiles

    def get_profile_by_id(self, profile_id: str) -> Profile | None:
        """Get a specific profile by ID.

        Args:
            profile_id: Profile ID to retrieve

        Returns:
            Profile object if found, None otherwise
        """
        result = self.collection.get(ids=[profile_id])

        if not result["documents"]:
            logger.warning(f"Profile {profile_id} not found")
            return None

        metadata = result["metadatas"][0]
        sql = result["documents"][0]

        return Profile(
            profile_id=metadata["profile_id"],
            name=metadata["name"],
            sql_code=sql,
            extract_job_id=metadata["extract_job_id"],
            output_tables=metadata["output_tables"].split(","),
        )

    def clear(self) -> None:
        """Clear all data from collection.

        Deletes the collection and recreates it empty.
        Use with caution in production!
        """
        logger.warning(f"Clearing all data from collection {self.collection.name}")

        self.client.delete_collection(self.collection.name)
        self.collection = self.client.create_collection(
            self.collection.name,
            metadata={"description": "SQL profiles for semantic search"},
        )

        logger.info("Collection cleared")

    def count(self) -> int:
        """Get count of profiles in vector store.

        Returns:
            Number of profiles stored
        """
        return self.collection.count()
