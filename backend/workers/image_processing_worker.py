# uv run --env-file .env -m workers.image_processing_worker
import asyncio
from datetime import datetime, timezone
import signal
import sys
import traceback

from beanie import PydanticObjectId

from app.config.cloudinary_client import _cloudinary_configured
from app.config.mongo_client import close_db, init_db
from app.config.redis_client import check_redis_connection, close_redis, redis_client
from app.constants.redis_keys import PREPROCESSING_QUEUE_KEY
from app.models.image_upload_job import ImageUploadJob, JobStage, JobStatus
from app.pipelines.upload_pipeline import analysis_pipeline, preprocessing_pipeline
from app.services.key_manager import init_on_startup
from app.util.execution_time import execution_time


@execution_time
async def process_job(job_id: str):
    try:
        print(f"Processing job: {job_id}")
        id = PydanticObjectId(job_id)
        job = await ImageUploadJob.get(id)

        if not job:
            print(f"Job not found: {job_id}")
            return None

        # Check job status - only proceed if QUEUED
        if job.status != JobStatus.QUEUED:
            print(f"Job {job_id} is in '{job.status}' status, expected '{JobStatus.QUEUED}'. Skipping.")
            return job

        # Update status to PROCESSING
        job.status = JobStatus.PROCESSING
        await job.save()

        try:
            if job.stage == JobStage.PREPROCESSING:
                await preprocessing_pipeline(job)
                # If preprocessing completed and queued for analysis, run stage 2 analysis immediately
                if job.stage == JobStage.ANALYSING and job.status == JobStatus.QUEUED:
                    job.status = JobStatus.PROCESSING
                    await job.save()
                    await analysis_pipeline(job)

            elif job.stage == JobStage.ANALYSING:
                await analysis_pipeline(job)

        except Exception as err:
            print(f"Error while processing job {job_id}: {err}", flush=True)
            traceback.print_exc()

    except Exception as e:
        print(f"Error processing job {job_id}: {e}", flush=True)
        traceback.print_exc()
        return None


async def init():
    if await check_redis_connection() == False:
        raise RuntimeError("Cannot connect to Redis. Please check your Redis server.")
    await init_db()
    _cloudinary_configured()
    await init_on_startup()


async def close():
    await close_redis()
    await close_db()


async def stop_worker():
    """Send a stop command to the Redis queue to stop running workers."""
    if await check_redis_connection() == False:
        raise RuntimeError("Cannot connect to Redis. Please check your Redis server.")
    await redis_client.rpush(PREPROCESSING_QUEUE_KEY, "STOP")
    print("Sent stop command to image_upload_jobs queue.")
    await close_redis()


async def get_next_job():
    return await redis_client.blpop(
        PREPROCESSING_QUEUE_KEY,
        timeout=2,
    )


async def worker():
    shutdown_event = asyncio.Event()

    def signal_handler():
        print("\nShutdown signal received. Stopping worker gracefully...", flush=True)
        shutdown_event.set()

    loop = asyncio.get_running_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        try:
            loop.add_signal_handler(sig, signal_handler)
        except (NotImplementedError, RuntimeError):
            pass

    try:
        await init()
        print("Worker started. Send 'STOP' to Redis queue or process signal to stop.")

        while not shutdown_event.is_set():
            blpop_task = asyncio.create_task(get_next_job())
            shutdown_wait_task = asyncio.create_task(shutdown_event.wait())

            done, pending = await asyncio.wait(
                [blpop_task, shutdown_wait_task],
                return_when=asyncio.FIRST_COMPLETED,
            )

            for task in pending:
                task.cancel()

            if shutdown_event.is_set():
                break

            result = blpop_task.result() if blpop_task in done else None

            if result is None:
                continue

            _, job_id = result

            if isinstance(job_id, bytes):
                job_id = job_id.decode("utf-8")

            await process_job(job_id)

    except asyncio.CancelledError:
        print("Worker task cancelled.", flush=True)
    except Exception as e:
        print(f"Worker encountered an error: {e}", flush=True)
        traceback.print_exc()
    finally:
        await close()
        print("Worker stopped.")


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] in ("--stop", "stop"):
        asyncio.run(stop_worker())
    else:
        asyncio.run(worker())