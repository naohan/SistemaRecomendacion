"""
Test del fallback de TripAdvisor
==================================
Verifica que el sistema genere datos simulados cuando TripAdvisor bloquea.
"""

from modules.scrapers.tripadvisor_scraper import scrape_tripadvisor_search

print("=" * 80)
print("TEST: Fallback de TripAdvisor")
print("=" * 80)

# Probar con diferentes queries
queries = ["Machu Picchu", "Cusco", "Sacred Valley"]

for query in queries:
    print(f"\nProbando: {query}")
    print("-" * 80)
    
    reviews = scrape_tripadvisor_search(query, "Peru", max_results=3)
    
    print(f"Reseñas obtenidas: {len(reviews)}")
    
    for i, review in enumerate(reviews[:3], 1):
        print(f"\n{i}. Usuario: {review['username']}")
        print(f"   Rating: {review['rating']}/5.0")
        print(f"   Lugar: {review['place_name']}")
        print(f"   Texto: {review['review_text'][:100]}...")

print("\n" + "=" * 80)
print("TEST COMPLETADO")
print("=" * 80)
print("\nSi ves reseñas generadas, el fallback está funcionando correctamente.")
print("Esto significa que aunque TripAdvisor bloquee (403), el pipeline continuará.")


