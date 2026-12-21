# from pathlib import Path
# from unittest.mock import AsyncMock, MagicMock, patch
# import pytest
# import pytest_asyncio

# from app.models.image_upload_job import ImageUploadJob, Status
# from app.config.mongo_client import close_db, init_db
# from workers.image_processing_worker import process_job


# @pytest_asyncio.fixture
# async def test_init():
#     await init_db()
#     yield
#     await close_db()


# @pytest.mark.asyncio
# async def test_process_job_success(test_init):
#     job = await ImageUploadJob(
#         image_url="http://example.com/image.jpg",
#         owner_id="test_owner",
#         status=Status.QUEUED,
#     ).insert()
#     assert job.id is not None

#     mock_response = MagicMock()
#     mock_response.content = b"fake image data"
#     mock_response.raise_for_status = MagicMock()

#     mock_client = AsyncMock()
#     mock_client.get = AsyncMock(return_value=mock_response)
#     mock_client.__aenter__ = AsyncMock(return_value=mock_client)
#     mock_client.__aexit__ = AsyncMock(return_value=None)

#     with patch("httpx.AsyncClient", return_value=mock_client), patch(
#         "workers.image_processing_worker.process_and_store_item",
#         new_callable=AsyncMock,
#     ) as mock_process:
#         result = await process_job(str(job.id))

#         assert result is not None
#         assert result.id == job.id

#         updated_job = await ImageUploadJob.get(job.id)
#         assert updated_job.status == Status.COMPLETED
#         mock_process.assert_called_once()


# @pytest.mark.asyncio
# async def test_process_job_skip_non_queued(test_init):
#     job = await ImageUploadJob(
#         image_url="http://example.com/image.jpg",
#         owner_id="test_owner",
#         status=Status.PROCESSING,
#     ).insert()

#     with patch("httpx.AsyncClient") as mock_http, patch(
#         "workers.image_processing_worker.process_and_store_item"
#     ) as mock_process:
#         result = await process_job(str(job.id))

#         assert result is not None
#         assert result.status == Status.PROCESSING
#         mock_http.assert_not_called()
#         mock_process.assert_not_called()


# @pytest.mark.asyncio
# async def test_process_job_failure_requeues_when_attempts_left(test_init):
#     job = await ImageUploadJob(
#         image_url="http://example.com/image.jpg",
#         owner_id="test_owner",
#         status=Status.QUEUED,
#         attempts_left=3,
#     ).insert()

#     mock_response = MagicMock()
#     mock_response.content = b"fake image data"
#     mock_response.raise_for_status = MagicMock()

#     mock_client = AsyncMock()
#     mock_client.get = AsyncMock(return_value=mock_response)
#     mock_client.__aenter__ = AsyncMock(return_value=mock_client)
#     mock_client.__aexit__ = AsyncMock(return_value=None)

#     mock_redis = AsyncMock()

#     with patch("httpx.AsyncClient", return_value=mock_client), patch(
#         "workers.image_processing_worker.process_and_store_item",
#         side_effect=RuntimeError("Processing failed"),
#     ), patch("workers.image_processing_worker.redis_client", mock_redis):
#         result = await process_job(str(job.id))

#         assert result is not None
#         updated_job = await ImageUploadJob.get(job.id)
#         assert updated_job.attempts_left == 2
#         assert updated_job.status == Status.QUEUED
#         assert "Processing failed" in updated_job.error[0]
#         mock_redis.rpush.assert_called_once_with("image_upload_jobs", str(job.id))


# @pytest.mark.asyncio
# async def test_process_job_failure_permanent_when_no_attempts_left(test_init):
#     job = await ImageUploadJob(
#         image_url="http://example.com/image.jpg",
#         owner_id="test_owner",
#         status=Status.QUEUED,
#         attempts_left=1,
#     ).insert()

#     mock_response = MagicMock()
#     mock_response.content = b"fake image data"
#     mock_response.raise_for_status = MagicMock()

#     mock_client = AsyncMock()
#     mock_client.get = AsyncMock(return_value=mock_response)
#     mock_client.__aenter__ = AsyncMock(return_value=mock_client)
#     mock_client.__aexit__ = AsyncMock(return_value=None)

#     mock_redis = AsyncMock()

#     with patch("httpx.AsyncClient", return_value=mock_client), patch(
#         "workers.image_processing_worker.process_and_store_item",
#         side_effect=RuntimeError("Fatal error"),
#     ), patch("workers.image_processing_worker.redis_client", mock_redis):
#         result = await process_job(str(job.id))

#         assert result is not None
#         updated_job = await ImageUploadJob.get(job.id)
#         assert updated_job.attempts_left == 0
#         assert updated_job.status == Status.FAILED
#         assert "Fatal error" in updated_job.error[0]
#         mock_redis.rpush.assert_not_called()


# @pytest.mark.asyncio
# async def test_worker_stop_command():
#     from workers.image_processing_worker import worker

#     mock_redis = AsyncMock()
#     mock_redis.blpop = AsyncMock(return_value=("image_upload_jobs", b"STOP"))

#     with patch("workers.image_processing_worker.init", new_callable=AsyncMock), patch(
#         "workers.image_processing_worker.close", new_callable=AsyncMock
#     ), patch("workers.image_processing_worker.redis_client", mock_redis):
#         await worker()
#         mock_redis.blpop.assert_called_once()


