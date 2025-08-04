from langchain_community.document_loaders import PyPDFLoader
from langchain_text_splitters import RecursiveCharacterTextSplitter
from langchain_google_genai import ChatGoogleGenerativeAI
from pinecone import Pinecone
from langchain_google_genai import GoogleGenerativeAIEmbeddings
from langchain_pinecone import PineconeVectorStore
from dotenv import load_dotenv

load_dotenv()
doc_loader = PyPDFLoader(file_path="ABC_College_Admission_Guide_2025.pdf")
docs = doc_loader.load()

text_splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=0)
texts = text_splitter.split_text(docs[0].page_content)

pc = Pinecone(api_key="pcsk_5j1Wjp_Jfh8VVyC3412rWB4VmjHNDwUECvFUM474ESHtC55NXw2fhXGWtbFmsQ1MYA3T9b")
index_name = "ibm"
if not pc.has_index(index_name):
    pc.create_index_for_model(
        name=index_name,
        cloud="aws",
        region="us-east-1",
        embed={
            "model": "llama-text-embed-v2",
            "field_map": {"text": "chunk_text"}
        }
    )
index = pc.Index(name=index_name)

gemini_embeddings = GoogleGenerativeAIEmbeddings(model="models/embedding-001", output_dimensionality=1024)


vectorstore = PineconeVectorStore(index_name="ibm", embedding=gemini_embeddings, pinecone_api_key="pcsk_5j1Wjp_Jfh8VVyC3412rWB4VmjHNDwUECvFUM474ESHtC55NXw2fhXGWtbFmsQ1MYA3T9b")
vectorstore.add_documents(docs)

def add_pdf_to_pinecone(pdf_path: str):
    """
    Loads a PDF, splits its content, and adds the documents to Pinecone.
    """
    doc_loader = PyPDFLoader(file_path=pdf_path)
    docs = doc_loader.load()
    text_splitter = RecursiveCharacterTextSplitter(chunk_size=100, chunk_overlap=0)
    vectorstore.add_documents(docs[0])
    print(f"Added {len(docs)} documents from {pdf_path} to Pinecone.")

def ask_question(question: str):
    embed = gemini_embeddings.embed_query(question)
    results = vectorstore.similarity_search(query=question, k=2)
    model = ChatGoogleGenerativeAI(model="gemini-1.5-flash")
    content = "\n\n".join(doc.page_content for doc in results)
    prompt = f"""
You are an intelligent college admission assistant. Use the provided context to answer the user's question accurately, clearly, and concisely.

Question:
{question}

Context:
{content}

Instructions:
- Answer the question based **only** on the context.
- If the answer is not present in the context, respond with "The information is not available in the provided documents."
- Do not include any information not backed by the context.

Answer:
"""
    bot = model.invoke(prompt)
    print(bot.content)

add_pdf_to_pinecone("ABC_College_Admission_Guide_2025.pdf")
ask_question("which courses are offered")
