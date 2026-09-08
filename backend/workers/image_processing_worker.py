import asyncio
from datetime import datetime, timezone
from pathlib import Path
import shutil
import signal
import sys
import traceback
import urllib.parse

from beanie import PydanticObjectId
import httpx

from app.models.image_upload_job import ImageUploadJob, Status
from app.pipelines.upload_pipeline import process_and_store_item
from app.services.key_manager import init_on_startup
from app.services.mongo_client import close_db, init_db
from app.services.redis_client import check_redis_connection, close_redis, redis_client
from app.util.execution_time import execution_time
from app.services.cloudinary_client import _cloudinary_configured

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
        if job.status != Status.QUEUED:
            print(f"Job {job_id} is in '{job.status}' status, expected '{Status.QUEUED}'. Skipping.")
            return job

        # Update status to PROCESSING
        job.status = Status.PROCESSING
        await job.save()

        # Prepare local tmp folder for downloaded job image
        job_tmp_dir = Path("tmp") / f"job_{job_id}"
        job_tmp_dir.mkdir(parents=True, exist_ok=True)

        parsed_url = urllib.parse.urlparse(job.image_url)
        ext = Path(parsed_url.path).suffix or ".jpg"
        temp_image_path = job_tmp_dir / f"image{ext}"

        try:
            # Download the file
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.get(job.image_url)
                response.raise_for_status()
                temp_image_path.write_bytes(response.content)

            # Call processing entry point
            await process_and_store_item(
                image_path=str(temp_image_path),
                owner_id=job.owner_id,
                upload_id=job_id,
            )

            job.status = Status.COMPLETED
            job.completed_at = datetime.now(timezone.utc)
            await job.save()

        except Exception as err:
            print(f"Error while processing job {job_id}: {err}", flush=True)
            job.attempts_left -= 1
            job.error.append(str(err))

            if job.attempts_left > 0:
                job.status = Status.QUEUED
                await job.save()
                await redis_client.rpush("image_upload_jobs", str(job.id))
                print(f"Re-queued job {job_id}. Attempts left: {job.attempts_left}", flush=True)
            else:
                job.status = Status.FAILED
                await job.save()
                print(f"Job {job_id} failed permanently after exhausting attempts.", flush=True)

        finally:
            # Clear tmp folder and files
            if job_tmp_dir.exists():
                shutil.rmtree(job_tmp_dir, ignore_errors=True)

            cutout_dir = Path("tmp") / "cutout" / job.owner_id / job_id
            if cutout_dir.exists():
                shutil.rmtree(cutout_dir, ignore_errors=True)

            output_file = Path("tmp") / "output" / f"{job_id}.png"
            if output_file.exists():
                output_file.unlink(missing_ok=True)

        return job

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
    await redis_client.rpush("image_upload_jobs", "STOP")
    print("Sent stop command to image_upload_jobs queue.")
    await close_redis()


async def get_next_job():
    return await redis_client.blpop(
        "image_upload_jobs",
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
            blpop_task = asyncio.create_task(
                get_next_job()
            )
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

            if job_id.upper() in ("STOP", "QUIT", "SHUTDOWN"):
                print("Received stop command from queue. Stopping worker...", flush=True)
                break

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