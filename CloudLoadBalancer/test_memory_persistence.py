
import os
import tempfile

from agent_memory import AgentMemory


# Use a temporary file so your actual project memory is untouched.
with tempfile.TemporaryDirectory() as temp_dir:

    memory_file = os.path.join(
        temp_dir,
        "agent_memory.json"
    )

    # Step 1: Create memory and store an experience.
    memory1 = AgentMemory(storage_path=memory_file)

    memory1.store_experience(
        workload_type="LIGHT_COMPUTE",
        traffic_state="NORMAL",
        selected_server="Server 2",
        actual_latency_ms=180,
        sla_limit_ms=500,
        sla_status="SLA_MET"
    )

    print("Memory before restart:", memory1.get_memory_size())

    # Step 2: Create a new instance using the same file.
    memory2 = AgentMemory(storage_path=memory_file)

    print("Memory after restart:", memory2.get_memory_size())
    print("Restored experience:", memory2.get_all_experiences())

    # Step 3: Verify persistence.
    assert memory2.get_memory_size() == 1
    assert memory2.get_all_experiences()[0]["selected_server"] == "Server 2"

    print("\nPERSISTENCE TEST PASSED")
