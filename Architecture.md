RAG Analyzer: System Overview & Data Pipeline
What Is the RAG Analyzer? (In Simple Words)
Retrieval-Augmented Generation (RAG) lets an artificial intelligence answer questions using private, sensitive documents without uploading any data to external cloud services.

Rather than running the entire workload on a single machine, the system divides the pipeline across three dedicated laptops. Each computer handles the specific stage best suited to its underlying hardware: storage and request coordination, vector mathematical calculations, and heavy AI text generation. This separation keeps the cluster modular, responsive, and completely functional in an offline environment.

Key advantages of this architecture include:

100% Local Privacy: Operates with zero internet connectivity required, ensuring all source documents remain strictly on-premises.
Modular Microservices: Components communicate as self-contained microservices over standard, lightweight HTTP APIs.
Hardware Efficiency: Distributes the pipeline to make optimal use of available CPU, memory, and specialized GPU resources across heterogeneous laptops.
The Three Nodes (Hardware & Roles)
The cluster utilizes three distinct physical machines, each dedicated to a single operational tier:

Node 1 — Control Plane (Dell Inspiron 15 3511)
OS: Arch Linux
Specs: 11th Gen Intel Core i5-1135G7 (4 cores / 8 threads), 16 GB RAM, Intel Iris Xe Graphics, 477 GB NVMe SSD + 931 GB SATA drive
Role: Acts as the central coordinator for the cluster. Hosts the primary FastAPI API Gateway on port 8000, the Qdrant Vector Database running in Docker on port 6333, a MinIO self-hosted S3 object store in Docker (API port 9000, Admin Web Console port 9001) for centralized document storage, and a lightweight SQLite database to track document hashes and sync state. End-users only query the system; admins manage all documents through MinIO.
Node 2 — Embedding Engine (Dell Precision 7530)
OS: CachyOS Linux
Specs: Intel Core i7-8850H (6 cores / 12 threads), 32 GB DDR4 RAM, NVIDIA Quadro P2000 (4 GB GDDR5 VRAM), 512 GB + 256 GB NVMe SSDs
Role: Serves as the cluster's text translator. Executes PyTorch with CUDA acceleration (sm_61) to host the BAAI/bge-small-en-v1.5 model via FastAPI on port 8001. It processes raw document passages and user search queries into 384-dimensional dense numerical vectors.
Node 3 — Inference Engine (HP Victus / JESSE-prajju)
OS: Windows 11 (ReviOS 11 25H2)
Specs: AMD Ryzen 7 8845HS, 16 GB DDR5 RAM (5600 MT/s), NVIDIA GeForce RTX 4060 Laptop GPU (8 GB VRAM), 477 GB SSD
Role: Functions as the cluster's generative core. Runs a local Large Language Model through Ollama or vLLM on port 11434. It evaluates synthesized context received from Node 1 to generate grounded natural language answers. It does not directly connect to or query the database.
Bird's-Eye View — Local Switch Network (No Tailscale)
Virtual networking software like Tailscale was removed from the design due to unnecessary routing hops, encryption overhead, and latency penalties that introduced lag even during basic interactive terminal sessions.

Instead, all three machines plug directly into a dedicated Gigabit Ethernet switch (such as a TP-Link Omada unmanaged or smart switch) via physical Ethernet cables. This forms an isolated, ultra-low-latency local area network (LAN). Because the Dell Inspiron 15 3511 lacks a built-in RJ-45 jack, it interfaces with the physical switch using a standard USB-to-Ethernet adapter.

       [Dell Inspiron 15 3511 - Control Plane (192.168.10.10)]
                                  |
                      [Gigabit Ethernet Switch]
                      /                       \
   [Dell Precision 7530 - Embeddings]   [HP Victus - LLM Inference]
           (192.168.10.11)                     (192.168.10.12)

Networking characteristics:

Static Local Addressing: Static private IPs are configured (e.g., 192.168.10.10, 192.168.10.11, and 192.168.10.12 with subnet mask 255.255.255.0), allowing services to resolve peer endpoints deterministically without requiring a DHCP server, router, or WAN uplink.
Sub-Millisecond Latency: Dedicated physical Gigabit links maintain sub-millisecond round-trip times, providing near-instantaneous SSH sessions and high-throughput vector payload transmission.
Air-Gapped Operation: All communication remains strictly confined to the physical Ethernet switch; no data passes over Wi-Fi channels or external networks.
Port Allocations:
Node 1 (192.168.10.10): FastAPI Gateway (8000), Qdrant Vector DB (6333), MinIO S3 API (9000), MinIO Admin Console (9001)
Node 2 (192.168.10.11): Embedding API (8001)
Node 3 (192.168.10.12): Local LLM Service (11434)
Data Pipeline — How Data Flows Across Devices
Phase 1: Document Ingestion Pipeline (Admin-Controlled via MinIO)

Admin -> MinIO (S3 Bucket) -> Webhook -> Inspiron FastAPI (Hash Check & Chunk) -> Switch -> Precision (Embed) -> Switch -> Inspiron (Store in Qdrant)

End-User Separation: End-users cannot upload or modify the knowledge base; public ingestion routes are disabled so users only access /query.
Step 1 (Admin Upload): An admin logs into the MinIO Web Console on the Inspiron (port 9001) and uploads, edits, or deletes documents inside a dedicated bucket (e.g., rag-docs).
Step 2 (Webhook & State Tracking): MinIO automatically fires an HTTP bucket notification webhook to an internal FastAPI endpoint. FastAPI checks a local SQLite manifest tracking each file's path and SHA-256 hash:
New file: proceeds directly to chunking and embedding.
Modified file: deletes the old vectors for that file in Qdrant first, then re-ingests to prevent stale duplicates.
Deleted file: removes its vectors from Qdrant so the LLM never cites removed documents.
Step 3 (Chunk & Send for Translation): FastAPI pulls the file from MinIO, splits it into smaller overlapping text chunks, and sends them in batches over the switch via HTTP POST to the Dell Precision 7530 (port 8001 /embed).
Step 4 (Vectorization): The Precision's Quadro P2000 GPU converts each text chunk into a 384-dimensional vector and returns the vectors over the switch.
Step 5 (Indexing): The Inspiron stores the vectors alongside their text and source metadata in Qdrant (port 6333) and saves the updated SHA-256 hash in SQLite. The HP Victus remains idle during ingestion.
Phase 2: Query Pipeline (Asking a Question)
User -> Inspiron -> Precision (Vectorize Question) -> Inspiron (Search Qdrant) -> Victus (Generate Answer) -> Inspiron -> User

Step 1 (Question Received): The user submits an inquiry to the Control Plane on the Inspiron through port 8000 (/query).
Step 2 (Question Vectorization): The Inspiron forwards the plain-text query across the switch to the Precision 7530 (port 8001 /embed), which translates the query into a matching 384-dimensional vector.
Step 3 (Similarity Search): The Inspiron uses the resulting vector to run a Cosine similarity search against its local Qdrant collection, identifying the top 3 to 4 most relevant text passages.
Step 4 (Prompt Assembly): The Inspiron constructs a single contextual prompt containing the user's initial question along with the retrieved document excerpts.
Step 5 (Answer Generation): The Inspiron sends the assembled prompt over the switch to the HP Victus (port 11434). The RTX 4060 GPU runs the local LLM to produce a response grounded strictly in the supplied excerpts.
Step 6 (Final Response): The HP Victus streams the completed text back to the Inspiron, which delivers the final answer and associated source citations to the user.
Quick Configuration Checklist
To verify connectivity across the physical switch, ensure the following settings are applied:

Configure static IP addresses on all three machines within the same subnet (e.g., 192.168.10.10, 192.168.10.11, and 192.168.10.12 with netmask 255.255.255.0).
Set the environment variables on the Dell Inspiron (.env) to reference the target nodes: EMBEDDING_SERVICE_URL=http://192.168.10.11:8001 and LLM_SERVICE_URL=http://192.168.10.12:11434.
Open required ports in local firewalls (ufw or firewalld on Linux, and Windows Defender Firewall on the Victus) to allow traffic from 192.168.10.0/24 on ports 8000, 8001, 9000, 9001, and 11434.
Configure all backend applications and servers to bind to 0.0.0.0 so they listen on the physical Ethernet network adapter rather than just the local loopback interface.
Run both Qdrant and MinIO in docker-compose.yml on the Inspiron, and configure a MinIO bucket notification webhook pointing to FastAPI's internal ingestion handler.
Lock down or remove any public /ingest endpoint so end-users only hit /query.

