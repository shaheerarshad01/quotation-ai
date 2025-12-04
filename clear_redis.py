import asyncio
import redis.asyncio as redis
import os
import json
from dotenv import load_dotenv

load_dotenv()

# Configuration
REDIS_URL = os.getenv("REDIS_URL")

# Queue keys (must match the webhook server)
QUEUE_KEY = "email_processing_queue"
PROCESSING_KEY = "emails_in_processing" 
COMPLETED_KEY = "completed_emails"
FAILED_KEY = "failed_emails"
STATS_KEY = "processing_stats"
EMAIL_CACHE_KEY = "email_cache"
PROCESSED_MESSAGES_KEY = "processed_message_ids"

async def clear_all_queues():
    """Clear all Redis queues and reset statistics"""
    try:
        # Connect to Redis
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        
        # Test connection
        await redis_client.ping()
        print("✅ Connected to Redis")
        
        # Get current stats before clearing
        print("\n📊 Current stats before clearing:")
        stats_before = await redis_client.hgetall(STATS_KEY)
        if stats_before:
            for key, value in stats_before.items():
                print(f"  {key}: {value}")
        
        # Get queue sizes before clearing
        queue_size = await redis_client.llen(QUEUE_KEY)
        processing_count = await redis_client.hlen(PROCESSING_KEY)
        completed_count = await redis_client.hlen(COMPLETED_KEY)
        failed_count = await redis_client.hlen(FAILED_KEY)
        cache_count = await redis_client.hlen(EMAIL_CACHE_KEY)
        processed_messages_count = await redis_client.scard(PROCESSED_MESSAGES_KEY)
        
        print(f"\n📋 Items to be cleared:")
        print(f"  Queue: {queue_size} items")
        print(f"  Processing: {processing_count} items") 
        print(f"  Completed: {completed_count} items")
        print(f"  Failed: {failed_count} items")
        print(f"  Email Cache: {cache_count} items")
        print(f"  Processed Messages: {processed_messages_count} items")
        
        total_items = queue_size + processing_count + completed_count + failed_count + cache_count + processed_messages_count
        
        if total_items == 0:
            print("\n🎉 No items to clear - all queues are already empty!")
            await redis_client.aclose()
            return
        
        # Confirm deletion
        print(f"\n⚠️  Total items to be deleted: {total_items}")
        confirm = input("Are you sure you want to clear ALL queues? (yes/no): ").strip().lower()
        
        if confirm not in ['yes', 'y']:
            print("❌ Operation cancelled")
            await redis_client.aclose()
            return
        
        print("\n🧹 Clearing queues...")
        
        # Clear all queues
        deleted_keys = []
        
        # Delete queue
        if queue_size > 0:
            await redis_client.delete(QUEUE_KEY)
            deleted_keys.append(f"Queue ({queue_size} items)")
        
        # Delete processing 
        if processing_count > 0:
            await redis_client.delete(PROCESSING_KEY)
            deleted_keys.append(f"Processing ({processing_count} items)")
        
        # Delete completed
        if completed_count > 0:
            await redis_client.delete(COMPLETED_KEY)
            deleted_keys.append(f"Completed ({completed_count} items)")
        
        # Delete failed
        if failed_count > 0:
            await redis_client.delete(FAILED_KEY)
            deleted_keys.append(f"Failed ({failed_count} items)")
        
        # Delete email cache
        if cache_count > 0:
            await redis_client.delete(EMAIL_CACHE_KEY)
            deleted_keys.append(f"Email Cache ({cache_count} items)")
        
        # Delete processed messages
        if processed_messages_count > 0:
            await redis_client.delete(PROCESSED_MESSAGES_KEY)
            deleted_keys.append(f"Processed Messages ({processed_messages_count} items)")
        
        # Reset stats to zero
        reset_stats = {
            "total_queued": 0,
            "total_processed": 0,
            "currently_processing": 0,
            "queue_size": 0,
            "completed_count": 0,
            "failed_count": 0
        }
        await redis_client.hset(STATS_KEY, mapping=reset_stats)
        deleted_keys.append("Statistics (reset to zero)")
        
        print("✅ Successfully cleared:")
        for key in deleted_keys:
            print(f"  ✓ {key}")
        
        # Verify clearing
        print("\n🔍 Verification - Current queue sizes:")
        print(f"  Queue: {await redis_client.llen(QUEUE_KEY)}")
        print(f"  Processing: {await redis_client.hlen(PROCESSING_KEY)}")
        print(f"  Completed: {await redis_client.hlen(COMPLETED_KEY)}")
        print(f"  Failed: {await redis_client.hlen(FAILED_KEY)}")
        print(f"  Email Cache: {await redis_client.hlen(EMAIL_CACHE_KEY)}")
        print(f"  Processed Messages: {await redis_client.scard(PROCESSED_MESSAGES_KEY)}")
        
        print("\n📊 Reset statistics:")
        new_stats = await redis_client.hgetall(STATS_KEY)
        for key, value in new_stats.items():
            print(f"  {key}: {value}")
        
        print("\n🎉 All queues successfully cleared!")
        
        # Close connection
        await redis_client.aclose()
        
    except redis.ConnectionError:
        print("❌ Failed to connect to Redis. Make sure Redis is running on localhost:6379")
        print("   You can start Redis with: docker run -d -p 6379:6379 redis:7-alpine")
    except Exception as e:
        print(f"❌ Error clearing queues: {e}")

async def show_queue_status():
    """Show current queue status without clearing"""
    try:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        await redis_client.ping()
        
        print("📊 Current Queue Status:")
        print(f"  Queue: {await redis_client.llen(QUEUE_KEY)} items")
        print(f"  Processing: {await redis_client.hlen(PROCESSING_KEY)} items")
        print(f"  Completed: {await redis_client.hlen(COMPLETED_KEY)} items")
        print(f"  Failed: {await redis_client.hlen(FAILED_KEY)} items")
        print(f"  Email Cache: {await redis_client.hlen(EMAIL_CACHE_KEY)} items")
        print(f"  Processed Messages: {await redis_client.scard(PROCESSED_MESSAGES_KEY)} items")
        
        stats = await redis_client.hgetall(STATS_KEY)
        if stats:
            print("\n📈 Statistics:")
            for key, value in stats.items():
                print(f"  {key}: {value}")
        
        await redis_client.aclose()
        
    except redis.ConnectionError:
        print("❌ Failed to connect to Redis. Make sure Redis is running.")
    except Exception as e:
        print(f"❌ Error getting status: {e}")

async def lookup_task_by_id():
    """Look up a specific task by task ID and show all details"""
    try:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
        await redis_client.ping()
        
        task_id = input("\n🔍 Enter task ID (full UUID or first 8 characters): ").strip()
        
        if not task_id:
            print("❌ Task ID cannot be empty")
            await redis_client.aclose()
            return
        
        print(f"\n🔎 Searching for task: {task_id}")
        found_task = None
        found_location = None
        
        # Search in all possible locations
        locations_to_search = [
            (PROCESSING_KEY, "Currently Processing"),
            (COMPLETED_KEY, "Completed"),
            (FAILED_KEY, "Failed")
        ]
        
        for location_key, location_name in locations_to_search:
            # Get all tasks from this location
            tasks = await redis_client.hgetall(location_key)
            
            for stored_task_id, task_data in tasks.items():
                # Check for exact match or partial match (first 8 chars)
                if stored_task_id == task_id or stored_task_id.startswith(task_id) or task_id in stored_task_id:
                    found_task = json.loads(task_data)
                    found_location = location_name
                    actual_task_id = stored_task_id
                    break
            
            if found_task:
                break
        
        # Also search in the main queue (FIFO list)
        if not found_task:
            queue_items = await redis_client.lrange(QUEUE_KEY, 0, -1)
            for item in queue_items:
                task_data = json.loads(item)
                stored_task_id = task_data.get("task_id", "")
                if stored_task_id == task_id or stored_task_id.startswith(task_id) or task_id in stored_task_id:
                    found_task = task_data
                    found_location = "Queued (Waiting)"
                    actual_task_id = stored_task_id
                    break
        
        if not found_task:
            print(f"❌ Task not found: {task_id}")
            print("💡 Try using the full UUID or check if the task has been cleaned up")
            await redis_client.aclose()
            return
        
        # Display task details
        print(f"\n✅ Found task in: {found_location}")
        print("=" * 60)
        print(f"📋 Task Details:")
        print(f"  Task ID: {actual_task_id}")
        print(f"  Status: {found_task.get('status', 'unknown')}")
        print(f"  Created: {format_timestamp(found_task.get('created_at'))}")
        print(f"  Started: {format_timestamp(found_task.get('started_at'))}")
        print(f"  Completed: {format_timestamp(found_task.get('completed_at'))}")
        
        # Calculate durations
        created_at = found_task.get('created_at')
        started_at = found_task.get('started_at')
        completed_at = found_task.get('completed_at')
        
        if created_at and started_at:
            queue_time = started_at - created_at
            print(f"  Queue Time: {queue_time:.2f} seconds")
        
        if started_at and completed_at:
            processing_time = completed_at - started_at
            print(f"  Processing Time: {processing_time:.2f} seconds")
        
        if created_at and completed_at:
            total_time = completed_at - created_at
            print(f"  Total Time: {total_time:.2f} seconds")
        
        # Email details
        email_data = found_task.get('email_data', {})
        if email_data:
            print(f"\n📧 Email Details:")
            print(f"  From: {email_data.get('from_email', 'unknown')}")
            print(f"  Original Sender: {email_data.get('original_sender_email', 'N/A')}")
            print(f"  Subject: {email_data.get('subject', 'No subject')}")
            print(f"  Email ID: {email_data.get('email_id', 'unknown')}")
            print(f"  Message ID: {email_data.get('internetMessageId', 'unknown')}")
            print(f"  Received: {email_data.get('receivedDateTime', 'unknown')}")
            print(f"  Attachments: {len(email_data.get('attachments', []))} files")
            
            # Show attachment filenames
            attachments = email_data.get('attachments', [])
            if attachments:
                print(f"  Attachment Files:")
                for i, att in enumerate(attachments, 1):
                    print(f"    {i}. {att.get('filename', 'unknown')}")
        
        # Result/Error details
        if found_task.get('result'):
            print(f"\n✅ Result:")
            result = found_task['result']
            if isinstance(result, dict):
                for key, value in result.items():
                    if key == 'result' and isinstance(value, dict):
                        # Nested result object
                        print(f"  {key}:")
                        for sub_key, sub_value in value.items():
                            print(f"    {sub_key}: {sub_value}")
                    else:
                        print(f"  {key}: {value}")
            else:
                print(f"  {result}")
        
        if found_task.get('error'):
            print(f"\n❌ Error:")
            print(f"  {found_task['error']}")
        
        await redis_client.aclose()
        
    except redis.ConnectionError:
        print("❌ Failed to connect to Redis. Make sure Redis is running.")
    except Exception as e:
        print(f"❌ Error looking up task: {e}")

def format_timestamp(timestamp):
    """Format timestamp for display"""
    if not timestamp:
        return "N/A"
    try:
        import datetime
        dt = datetime.datetime.fromtimestamp(timestamp)
        return dt.strftime("%Y-%m-%d %H:%M:%S")
    except:
        return str(timestamp)
    
def main():
    """Main function with menu"""
    print("🔧 Redis Queue Management Tool")
    print("=" * 40)
    print("1. Clear all queues")
    print("2. Show queue status only")
    print("3. Look up task by ID") 
    print("4. Exit")           
    
    while True:
        choice = input("\nSelect option (1-4): ").strip() 
        
        if choice == "1":
            asyncio.run(clear_all_queues())
            break
        elif choice == "2":
            asyncio.run(show_queue_status())
            break
        elif choice == "3":                              
            asyncio.run(lookup_task_by_id())
            break
        elif choice == "4":                            
            print("👋 Goodbye!")
            break
        else:
            print("❌ Invalid option. Please choose 1, 2, 3, or 4.")

if __name__ == "__main__":
    main()