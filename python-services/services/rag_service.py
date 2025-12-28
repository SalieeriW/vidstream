from langchain_community.llms import Ollama
from typing import Dict, Any, Optional
import chromadb
from sentence_transformers import SentenceTransformer
import os
import requests
import time

class RAGService:

    def __init__(self, chroma_path: str = "/tmp/vidstream/rag_knowledge",
                 model_name: str = "qwen2.5:7b"):
        ollama_base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
        self.llm = Ollama(model=model_name, base_url=ollama_base_url, timeout=300)
        self.chroma_client = chromadb.PersistentClient(path=chroma_path)
        self.embedding_model = SentenceTransformer('paraphrase-multilingual-mpnet-base-v2')
        print(f"RAG service initialized with model: {model_name}")

    def generate_notes(self, course_id: int, language: str = "en",
                      include_sources: bool = True) -> Dict[str, Any]:
        try:
            collection_name = f"course_{course_id}_mixed"
            print(f"Generating notes for course {course_id} in {language}")
            
            collection = self.chroma_client.get_collection(collection_name)
            print(f"Collection '{collection_name}' found")

            query = self._get_summary_query(language)
            print(f"Querying collection with: {query}")
            
            query_embedding = self.embedding_model.encode([query])[0].tolist()
            print(f"Generated query embedding with dimension: {len(query_embedding)}")
            
            results = collection.query(query_embeddings=[query_embedding], n_results=30)
            
            if not results['documents'] or len(results['documents'][0]) == 0:
                return {
                    "success": False,
                    "error": f"No documents found in collection for course {course_id}"
                }
            
            context = "\n\n".join(results['documents'][0])
            print(f"Retrieved {len(results['documents'][0])} documents for context")
            print(f"Context length: {len(context)} characters")

            prompt = self._get_notes_prompt(language, context, include_sources)
            print("Invoking LLM to generate notes...")
            
            print("Generating notes (this may take 30-60 seconds)...")
            max_retries = 3
            retry_delay = 15
            notes = None
            last_error = None
            
            for attempt in range(max_retries):
                try:
                    print(f"Attempt {attempt + 1}/{max_retries} to invoke LLM...")
                    notes = self.llm.invoke(prompt)
                    if notes and len(notes) > 0:
                        print(f"Notes generated successfully, length: {len(notes)}")
                        break
                    else:
                        raise Exception("LLM returned empty response")
                except Exception as llm_error:
                    last_error = llm_error
                    error_msg = str(llm_error)
                    print(f"Attempt {attempt + 1} failed: {error_msg}")
                    
                    if attempt < max_retries - 1:
                        print(f"Waiting {retry_delay} seconds before retry...")
                        time.sleep(retry_delay)
                        retry_delay += 10
                    else:
                        break
            
            if notes is None:
                error_msg = f"Error invoking LLM after {max_retries} attempts: {str(last_error)}"
                print(f"ERROR: {error_msg}")
                import traceback
                traceback.print_exc()
                return {
                    "success": False,
                    "error": error_msg,
                    "traceback": traceback.format_exc()
                }

            return {
                "success": True,
                "language": language,
                "notes": notes,
                "sources_count": len(results['documents'][0]) if include_sources else 0
            }

        except Exception as e:
            import traceback
            error_trace = traceback.format_exc()
            print(f"Error in generate_notes for course {course_id}: {error_trace}")
            return {
                "success": False,
                "error": str(e),
                "traceback": error_trace
            }

    def _get_summary_query(self, language: str) -> str:
        queries = {
            "en": "Summarize all key concepts, formulas, and examples from this course",
            "es": "Resume todos los conceptos clave, fórmulas y ejemplos de este curso",
            "ca": "Resumeix tots els conceptes clau, fórmules i exemples d'aquest curs"
        }
        return queries.get(language, queries["en"])

    def _get_notes_prompt(self, language: str, context: str, include_sources: bool) -> str:
        source_instruction = {
            "en": "\n- Cite sources with [Source: Video HH:MM:SS, Slide N]" if include_sources else "",
            "es": "\n- Cita fuentes con [Fuente: Video HH:MM:SS, Diapositiva N]" if include_sources else "",
            "ca": "\n- Cita fonts amb [Font: Vídeo HH:MM:SS, Diapositiva N]" if include_sources else ""
        }

        prompts = {
            "en": f"""
Generate structured course notes in English based on the following content:

{context}

Required format:
# Course Title

## 1. Key Concepts
- List main concepts
- Brief explanation of each

## 2. Important Formulas/Algorithms
- Present key formulas or algorithms
- Explain variables and complexity

## 3. Examples
- Include examples from lecture
- Show step-by-step solutions

## 4. Summary
- Key takeaways
- Important points to remember

IMPORTANT:
- Write in formal academic English
- Use correct technical terminology
- Only include information from provided content
- Do not invent data not present{source_instruction["en"]}
""",
            "es": f"""
Genera apuntes estructurados en español basados en el siguiente contenido:

{context}

Formato requerido:
# Título del Curso

## 1. Conceptos Clave
- Lista de conceptos principales
- Explicación breve de cada uno

## 2. Fórmulas/Algoritmos Importantes
- Presenta fórmulas o algoritmos clave
- Explica variables y complejidad

## 3. Ejemplos
- Incluye ejemplos de la clase
- Muestra soluciones paso a paso

## 4. Resumen
- Puntos clave para recordar
- Conceptos importantes

IMPORTANTE:
- Escribe en español académico formal
- Usa terminología técnica correcta
- Solo incluye información del contenido proporcionado
- No inventes datos que no estén presentes{source_instruction["es"]}
""",
            "ca": f"""
Genera apunts estructurats en català basats en el següent contingut:

{context}

Format requerit:
# Títol del Curs

## 1. Conceptes Clau
- Llista de conceptes principals
- Explicació breu de cadascun

## 2. Fórmules/Algorismes Importants
- Presenta fórmules o algorismes clau
- Explica variables i complexitat

## 3. Exemples
- Inclou exemples de la classe
- Mostra solucions pas a pas

## 4. Resum
- Punts clau per recordar
- Conceptes importants

IMPORTANT:
- Escriu en català acadèmic formal
- Utilitza terminologia tècnica correcta
- Només inclou informació del contingut proporcionat
- No inventis dades que no siguin presents{source_instruction["ca"]}
"""
        }

        return prompts.get(language, prompts["en"])
