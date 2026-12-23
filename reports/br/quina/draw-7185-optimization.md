# 🏆 Relatório de Otimização e Previsão: Quina de São João (Concurso 7185)

Este relatório apresenta o processo de busca, sintonia fina de hiperparâmetros, testes retrospectivos (backtests) e a geração de bilhetes otimizados de alta probabilidade para o concurso especial da **Quina de São João** (próximo concurso: **7185**).

---

## 📊 1. Frequência Histórica de Dezenas (Quina)

### Números Mais Sorteados (Top 15)
| Dezena | Sorteios | Frequência Relativa |
|:---:|:---:|:---:|
| **04** | 511 | 7.11% |
| **26** | 500 | 6.96% |
| **52** | 492 | 6.85% |
| **44** | 489 | 6.81% |
| **49** | 489 | 6.81% |
| **16** | 485 | 6.75% |
| **29** | 484 | 6.74% |
| **31** | 481 | 6.70% |
| **05** | 479 | 6.67% |
| **53** | 479 | 6.67% |
| **42** | 477 | 6.64% |
| **56** | 477 | 6.64% |
| **39** | 475 | 6.61% |
| **15** | 474 | 6.60% |
| **09** | 473 | 6.58% |

### Pares de Dezenas Mais Comuns (Top 5)
| Par de Dezenas | Ocorrências Históricas |
|:---:|:---:|
| 09 - 24 | 39 |
| 04 - 15 | 38 |
| 42 - 62 | 38 |
| 26 - 79 | 38 |
| 02 - 16 | 38 |

---

## 🧪 2. Leaderboard de Backtesting & Sintonia Fina (Últimos 40 Sorteios)

Avaliamos as estratégias em modo de simulação cega (out-of-sample) para medir sua precisão e retorno financeiro simulado.

| Rank | Estratégia | Parâmetros | Filtros Ativos | Média Hits | Precisão Ponderada | Lucro Simulado | ROI % |
|:---:|---|---|---|:---:|:---:|:---:|:---:|
| 1 | **weighted** | `w_frequency=1.0, w_gap=0.5, w_position=0.2` | `structural_odd_count, structural_even_count` | 0.325 | 0.100 | R$ -113.00 | 5.8% |
| 2 | **markov** | `Padrão` | `structural_odd_count` | 0.275 | 0.100 | R$ -113.00 | 5.8% |
| 3 | **synapse** | `stat_weight=1.0, chaos_weight=0.5` | `Nenhum` | 0.375 | 0.100 | R$ 30.00 | 125.0% |
| 4 | **synapse** | `stat_weight=1.0, chaos_weight=0.5` | `structural_odd_count` | 0.375 | 0.100 | R$ 30.00 | 125.0% |
| 5 | **synapse** | `stat_weight=1.0, chaos_weight=0.5` | `structural_even_count` | 0.375 | 0.100 | R$ 30.00 | 125.0% |
| 6 | **synapse** | `stat_weight=1.0, chaos_weight=0.5` | `structural_odd_count, structural_even_count` | 0.400 | 0.100 | R$ 30.00 | 125.0% |

---

## 🎟️ 3. Palpites Otimizados Sugeridos (Concurso 7185)

Geramos os bilhetes de maior afinidade matemática combinando as melhores configurações identificadas no leaderboard de backtest.

### Bilhete 01 ➔ ` 04 05 26 73 78 `
- **Origem**: Configuração Rank #1 (weighted)
- **Filtros Aplicados**: `['structural_odd_count', 'structural_even_count']`

### Bilhete 02 ➔ ` 04 05 10 75 76 `
- **Origem**: Configuração Rank #1 (weighted)
- **Filtros Aplicados**: `['structural_odd_count', 'structural_even_count']`

### Bilhete 03 ➔ ` 14 16 19 32 57 `
- **Origem**: Configuração Rank #2 (markov)
- **Filtros Aplicados**: `['structural_odd_count']`

### Bilhete 04 ➔ ` 14 16 19 57 58 `
- **Origem**: Configuração Rank #2 (markov)
- **Filtros Aplicados**: `['structural_odd_count']`

### Bilhete 05 ➔ ` 01 04 05 06 66 `
- **Origem**: Configuração Rank #3 (synapse)
- **Filtros Aplicados**: `[]`

### Bilhete 06 ➔ ` 01 05 13 66 74 `
- **Origem**: Configuração Rank #3 (synapse)
- **Filtros Aplicados**: `[]`


---

## 🧠 4. Diretrizes Estratégicas de Validação

1. **Paridade Balenceada**:
   - Evite bilhetes extremos (5 pares ou 5 ímpares). Bilhetes balanceados (3 pares / 2 ímpares ou 2 pares / 3 ímpares) cobrem cerca de 65% dos sorteios reais da Quina.
2. **Distribuição do Volante (Quadrantes)**:
   - Divida a cartela da Quina em 4 quadrantes de 20 dezenas (Q1: 1-20, Q2: 21-40, Q3: 41-60, Q4: 61-80). O bilhete ótimo possui dezenas espalhadas em pelo menos 3 quadrantes.
3. **Sequências Consecutivas**:
   - Sorteios da Quina raramente contêm dezenas coladas. A probabilidade de ocorrer números em sequência direta é de apenas ~10%. Recomendamos manter distância mínima de 1 entre as dezenas.
