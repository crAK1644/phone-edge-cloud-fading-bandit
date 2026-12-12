# Related work (LOG.md C-32)

Written 2026-11-23, **after** the final runs. Nothing here changed the experiment; it changes only how we describe our work and what we claim is new.

**How each source was checked:**
- Every reference below except [2] was matched against its DOI record (Crossref) or its arXiv page. Reference [2], the EdgeCloudSim Modelling Guide, is a PDF in the EdgeCloudSim code repository, so it was checked against that PDF in our clone (on 2026-12-04, in C-36).
- Then 7 independent skeptic agents re-checked every claim against the sources. They flagged 53 of 181 claims; all were addressed here, and a second check confirmed the fixes (LOG.md C-32). The "Read" notes cannot be checked from the sources, because they describe our own reading.

**The "Read" note says how much of each paper we actually read:**
- **full:** the whole text (an arXiv version or a local PDF);
- **abstract:** the abstract only;
- **code:** the EdgeCloudSim source in our clone.

## 1. In one line (for the slide)

> **What exists.** Forgetting bandits for offloading already exist: discounted UCB [6], discounted sampling [7] and a sliding window [8]. But they were tested in small custom models, with no phone / edge / cloud choice. In EdgeCloudSim, the bandits used so far never forget (sample_app5's ALTO-style bandit [3], [4], and the bandits of [5]); [5]'s regression adapts only through its learning rate, after a warm-up batch; and the other learners there need a training phase first [3], [10].
>
> **What we test.** A bandit that needs no training phase. It forgets by the clock and counts failures at a fixed cost. It also clears its edge and cloud notes at each new place, which the ablation found helps slightly at 100 phones (failed % only) and costs a little on both measures from 400 phones on. We test it in EdgeCloudSim against the professor's bandit and the tutorial rules, with an ablation.
>
> **What we find.**
> - From 800 phones on, it fails fewer tasks than every rival except MOBILE_UTIL, which beats it on both measures at 1000 phones. Against PLAIN, this lead comes from augmented reality (AR) tasks only: for Health and Infotainment, PLAIN's mean failed % is 2-5 times lower than ours at 800-1000 phones.
> - At 100-600 phones some rivals beat ours: the two edge-first rules (EDGE_UTIL, UTILIZATION_BASED) are better on both measures at 100-500. PLAIN fails fewer tasks (100-600 phones) and is also faster at 300-700 phones, so it is better on both measures at 300-600. NETWORK_BASED is better on both measures at 500-600 phones.
> - There is no single winner.

## 2. One-slide table

Ours is the last row. "Doors" means the places a task can run. "Forgets?" means: do old results lose weight over time?

| Work | Learner | Forgets? | Failures in the learner's score? | Doors | Tested in |
|---|---|---|---|---|---|
| Sun et al. 2019 (ALTO) [4] | UCB, input-size-aware | no (new vehicles get extra exploration) | no | nearby vehicles | MATLAB + Veins |
| Sonmez et al. 2021 [3] | ML (classifier + regressor), trained offline | no | yes (predicts failure) | edge, cloud via roadside unit, cloud via cellular | EdgeCloudSim |
| Al-Tarawneh & Alnawayseh 2021 [5] | UCB / soft-max bandits; best: online regression per app | bandits: no; regression: only through its learning rate | yes (reward 0 or penalty time) | as [3] | EdgeCloudSim (modified vehicle scenario) |
| Zhu et al. 2018 (TOD) [6] | discounted UCB | yes, every decision, all arms | deadline-based reward; dropped tasks give no feedback | itself + 9 helper nodes | custom model |
| Rahman et al. 2020 (Sisyphus) [7] | discounted, sampling-based bandit | yes, per play of that server | deadline miss = 0 | several edge servers | custom model, 1 user |
| Bozorgchenani et al. 2022 [8] | two methods: sliding-window UCB; off-policy with change detection | yes | task loss modelled, but not in the bandit cost | networks / base stations | custom model |
| Wang & Zhang 2024 [9] | switches ε-greedy ↔ UCB1 by task-size variance | no | no | all local, or local part + 1 of 2 edge servers | custom model, 6 users |
| Yamansavascilar et al. 2023 (DeepEdge) [10] | deep RL (DDQN), trained before use | no | yes (−1 reward) | local edge, other edge, cloud | EdgeCloudSim, 200-2400 devices, 40 seeds |
| Egwuche et al. 2025 [11] | deep RL (DQN + CNN), trained offline | no | yes (penalty) | local, edge servers | custom model, 5-50 devices |
| **Ours (FADING_BANDIT)** | **UCB, one notebook per phone** | **yes, half-life 60 s of simulated time; edge and cloud lines cleared at a new place** | **yes (fixed score F = 4; by the code, most edge/cloud failures caused by moving never reach a decision: their notes are dropped, or wiped at the phone's first choice from the new place; how many was not measured)** | **phone, edge, cloud** | **EdgeCloudSim, 100-1000 phones, 10 seeds** |

## 3. What each work is, and how ours differs

### 3.1 Where our setup and rivals come from

- **EdgeCloudSim [1]** is the simulator we build on. Read: code only.
- **The app table and phone speed** are tutorial 2's config, documented in the Modelling Guide [2]: AR, Health and Infotainment, and 4000 MIPS (CONFIG.md).
- **The 5 simple rules, with their thresholds,** come from tutorials 2 and 3 [2]:
  - MOBILE_UTIL and EDGE_UTIL come from tutorial 2 (phone or edge);
  - NETWORK_BASED and UTILIZATION_BASED come from tutorial 3 (edge or cloud).

  Rules of the same two kinds, with other thresholds (6 Mbps, 80%), are also rivals in the authors' fuzzy-orchestration work [15]. Read: code only (sample_app4, the code of [15]).

  We merged the two tutorials into one 3-door choice. So our RANDOM splits 1/3 per door, where each tutorial splits 50/50 over two doors. Read: full (local PDF and code).
- **PLAIN_BANDIT** is the UCB bandit of EdgeCloudSim's sample_app5 (`MultiArmedBanditHelper`).
  - In the paper behind sample_app5 [3], it is a **rival**. That paper proposes an offline-trained classifier (will the task fail?) plus a regressor (how long will it take?).
  - The bandit's formula follows ALTO [4]: it explores less for big tasks.
  - It keeps **one notebook shared by all phones**.

  **Porting changes** (LOG.md D-8):
  - our 3 doors;
  - the task-length range taken over all apps;
  - a zero length read as 1 MI;
  - starting delays computed the sample_app5 way for our 3 doors, without its zero-delay swap.

  **2 settings changed:**
  - BETA = 0.1 instead of 1. It was tuned on a grid shared with ours. R-6 (pilot seeds) found its best value is 0.01, ten times lower. That helps PLAIN at 200 and 600 phones but hurts it at 1000 (only these 3 phone counts were tried), so our heavy-load lead stays.
  - It hears every failure (D-7.3). But, as in sample_app5, a failure scores a fixed 1.25 / 2 / 2.75 s, so for our apps a failure can look better than a slow success (LOG.md F-1).

  Read: [3] abstract + code; [4] full.

### 3.2 Bandits for offloading, tested in EdgeCloudSim

- **Al-Tarawneh & Alnawayseh [5]** is the closest earlier work in the same simulator. On a modified version of the sample_app5 vehicle scenario, it tests:
  - UCB and soft-max bandits, both one shared bandit and one per app;
  - online linear regression per door and per app, started from a round-robin warm-up batch.

  **Results:** their best method (regression per app) failed 73% fewer tasks than the sample_app5 bandit at 1700 vehicles. Their plain UCB versions did well at light load and fell behind under congestion. That matches what we see for PLAIN.

  **Differences:**
  - their bandits average all of the past and never forget;
  - their regression adapts only through its learning rate;
  - their scores are absolute: reward 0 or a penalty time. Ours is relative to the app's average task time alone on the phone, and a failure costs 4 of those units;
  - they test vehicles, with no run-on-device door;
  - they give no seed count and no error bars.

  Read: full.

### 3.3 Bandits that forget (the idea we share)

- **Discounted UCB** was first proposed by Kocsis & Szepesvári (2006), as credited in [13], and analysed by Garivier & Moulines [13]. At every decision, all arms' old results lose a fixed share of their weight, whether played or not.

  **Ours fades the same way, but differs in 3 ways:**
  - **The clock:** ours fades by **simulated clock time** (half every 60 s), not per decision. So a phone that sends few tasks forgets more between its decisions.
  - **The bonus:** ours uses the sample_app5 bonus formula.
  - **The scale:** ours minimises a cost with no upper limit.

  So ours is **a clock-time variant of discounted UCB**, and the paper's proofs do not carry over to it. Read: full for the 2008 arXiv preprint (titled "...Non-Stationary Bandit Problems") and the ALT talk slides; the ALT 2011 text itself was not read.
- **TOD, Zhu et al. [6]:** discounted UCB for choosing which fog node runs a task. It is an early use of our forgetting idea in offloading.
  - **Setup:** 1 task node + 9 helpers, whose CPU speeds jump (×16 or ÷16) at times the learner does not know.
  - **Failures:** a task that misses its deadline fails, but a dropped task gives the learner no feedback.
  - **Mobility:** none.

  Read: full.
- **Sisyphus, Rahman et al. [7]:** a discounted, sampling-based bandit (not UCB).
  - **How it forgets:** an arm's old results fade each time that same server is played again.
  - **Result:** it beats discounted UCB when servers' load and links change.
  - **Setup:** 1 user, a custom model; a deadline miss scores 0.

  Read: full.
- **Bozorgchenani et al. [8]:** two methods for choosing a vehicle's network:
  - an on-line sliding-window UCB;
  - an off-policy method that uses change detection and logged data.

  Their sliding-window UCB beat TOD [6]. So between the two ways of forgetting, a window did better than discounting there.

  Task loss is modelled when a vehicle leaves coverage too soon. Base-station choice and relaying reduce it, not the bandit. Read: full, apart from the last ~3% of the text.
- **Wang & Zhang [9]:** a central bandit that switches between ε-greedy and UCB1 when recent task sizes vary a lot. It does not forget old results. Toy model: 6 users, 2 edge servers, no cloud and no failures. Read: full for the arXiv preprint (its title lacks "Mobile"); the table row describes the preprint, and the ICASSP text was not read.

### 3.4 Deep learning instead of a bandit

- **DeepEdge [10]** is co-authored by the EdgeCloudSim authors. It uses deep Q-learning in EdgeCloudSim, with 200-2400 devices and 40 seeds.
  - **Result:** all methods are similar up to 1600 devices. Above 1800 devices it fails fewer tasks than the network-based, utilization-based, hybrid and fuzzy orchestrators of [15], but its service time is higher.
  - **Cost:** it needed a training phase (101 episodes, over 30 hours) before use.
  - **Doors:** running on the phone is not one of its choices.

  Read: full (arXiv).
- **Egwuche et al. [11]:** deep Q-learning with a CNN, for IoT devices choosing local or edge, with no cloud.
  - **Setup:** trained offline in a custom simulator, with 5-50 devices and no seeds.
  - **Stability:** at 20 users with a 512-sample replay memory, training was unstable; with 2048 it was steadier but still did not converge to an optimum.

  Read: full (local PDF).

**Our angle against deep learning:**
- Ours has no training phase before use and no neural network.
- Its memory is 8 numbers per phone: 3 faded sums, 3 faded counts, the time of the last fade, and the current place.
- Its 3 settings (h, F, BETA) were tuned beforehand in 360 pilot runs, shared with PLAIN's BETA. That took about 13 h of wall time with 7 runs in parallel, about 90 run-hours.
- The cost: it can only learn which door is better on average right now, not a rule that depends on the network state.

### 3.5 Background

- **UCB1 [12]** is the ancestor of both bandits. Its guarantee assumes each door's results come from a fixed distribution (the mean never changes) and lie in [0, 1]. Neither holds here. Read: full.
- **Mach & Becvar [14]** is a survey of mobile edge computing. It names the offloading decision (run on the device, or offload to the edge rather than a distant cloud) and mobility management as core research areas. Read: abstract.
- **EMM [16]**, by the ALTO group, picks a moving user's serving base station with bandit learning while the candidate set changes. It is earlier work on bandits whose options change with mobility. Ours simply clears the edge and cloud notes at a new place. Read: abstract.
- **DEBO [17]:** many users each run their own bandit for offloading, epoch by epoch, and reach the best user-server assignment without a central controller. In ours, 100-1000 phones learn alone and meet only through shared congestion. Read: abstract.

## 4. What this changes in our own words (honesty notes)

1. **"Forgetting is new" must not be claimed.**
   - Discounted UCB [6], discounted sampling [7] and sliding-window UCB [8] were used for offloading before.
   - "Treat new options specially" also has precedents: ALTO's fresh exploration for newly seen vehicles [4], and EMM [16].
   - Running EdgeCloudSim at scale with many seeds is not new either: DeepEdge used up to 2400 devices and 40 seeds [10].

   **What is new here:**
   - the **combination**: clock-time fading, clearing edge and cloud notes at each new place, and failures counted at a fixed cost;
   - the **test**: in EdgeCloudSim with a phone door, against the professor's bandit and the tutorial rules, with an ablation of each part.
2. **"Our learner is discounted UCB" (LOG.md D-7.6) is slightly too strong.** Better: "a clock-time variant of discounted UCB".
3. **Ours is not a "per app type" (contextual) bandit.**
   - Each phone keeps one notebook with 3 lines (`FadingBandit.java:20-21`).
   - Each phone runs one app type, so the notebook only ever sees that app.
   - The app type also enters through the score: 1.0 = the app's average task alone on the phone (D-9).
4. **The wipe is not a selling point.**
   - The ablation found that clearing the notes at a new place helps only a little, at 100 phones. It costs a little from 400 phones on (C-25).
   - Edge and cloud notes sent from a place the phone has left are dropped once the phone has sent a task from its new place (D-8); phone notes are kept. Until then, such a note is still written down, but the phone's first choice from the new place clears the edge and cloud lines. So an edge or cloud failure caused by moving can count only until that first choice, and by the code most of these failures never reach a decision. How many do was never measured. They are 66-78% of our failed tasks at 100-500 phones and 31% at 1000 (summary.csv: failed: moved away % ÷ failed %, means).
5. **The closest works were found only now, after the runs.**
   - TOD [6], Sisyphus [7], [8], DeepEdge [10], EMM [16] and DEBO [17] were not known when the learner was designed (D-7).
   - [5] was known then only by its title and abstract (CONFIG.md §7).
6. **CONFIG.md §7 had 4 details that were weak or wrong** (a note there says the same):
   - [3] is from 2021 (vol. 22), not 2020;
   - ALTO does **not** forget old results, so it does not support our forgetting idea;
   - ALTO's "up to 30% lower delay than UCB" is with 1 task-generating vehicle; with 10 it is 13% (Veins highway, one arrival setting);
   - [5]'s best method is online regression, not a bandit, and its bandits never forget.

   Also, [9] was later published at ICASSP 2024.

## 5. References

[1] C. Sonmez, A. Ozgovde, C. Ersoy, "EdgeCloudSim: An environment for performance evaluation of edge computing systems," *Transactions on Emerging Telecommunications Technologies*, vol. 29, no. 11, e3493, 2018. doi:10.1002/ett.3493

[2] C. Sonmez, "Modelling and Simulation of Edge Computing Environments" (EdgeCloudSim Modelling Guide, tutorials 1-5), EdgeCloudSim repository, `doc/EdgeCloudSim_ModellingGuide.pdf`, Oct. 2025. Not peer-reviewed.

[3] C. Sonmez, C. Tunca, A. Ozgovde, C. Ersoy, "Machine Learning-Based Workload Orchestrator for Vehicular Edge Computing," *IEEE Transactions on Intelligent Transportation Systems*, vol. 22, no. 4, pp. 2239-2251, 2021. doi:10.1109/TITS.2020.3024233

[4] Y. Sun, X. Guo, J. Song, S. Zhou, Z. Jiang, X. Liu, Z. Niu, "Adaptive Learning-Based Task Offloading for Vehicular Edge Computing Systems," *IEEE Transactions on Vehicular Technology*, vol. 68, no. 4, pp. 3061-3074, 2019. doi:10.1109/TVT.2019.2895593 (arXiv:1901.05205)

[5] M. A. B. Al-Tarawneh, S. E. Alnawayseh, "Performance Assessment of Context-aware Online Learning for Task Offloading in Vehicular Edge Computing Systems," *International Journal of Advanced Computer Science and Applications*, vol. 12, no. 4, pp. 304-320, 2021. doi:10.14569/IJACSA.2021.0120439

[6] Z. Zhu, T. Liu, S. Jin, X. Luo, "Learn and Pick Right Nodes to Offload," in *Proc. IEEE GLOBECOM*, 2018, pp. 1-6. doi:10.1109/GLOCOM.2018.8648042 (arXiv:1804.08416)

[7] A. U. Rahman, G. Ghatak, A. De Domenico, "An Online Algorithm for Computation Offloading in Non-Stationary Environments," *IEEE Communications Letters*, vol. 24, no. 10, pp. 2167-2171, 2020. doi:10.1109/LCOMM.2020.3004523 (arXiv:2006.12032)

[8] A. Bozorgchenani, S. Maghsudi, D. Tarchi, E. Hossain, "Computation Offloading in Heterogeneous Vehicular Edge Networks: On-Line and Off-Policy Bandit Solutions," *IEEE Transactions on Mobile Computing*, vol. 21, no. 12, pp. 4233-4248, 2022. doi:10.1109/TMC.2021.3082927 (arXiv:2008.06302)

[9] L. Wang, J. Zhang, "Adaptive Multi-Armed Bandit Learning for Task Offloading in Mobile Edge Computing," in *Proc. IEEE ICASSP*, 2024, pp. 5285-5289. doi:10.1109/ICASSP48485.2024.10445952 (preprint: arXiv:2306.05856, 2023, titled without "Mobile")

[10] B. Yamansavascilar, A. C. Baktir, C. Sonmez, A. Ozgovde, C. Ersoy, "DeepEdge: A Deep Reinforcement Learning Based Task Orchestrator for Edge Computing," *IEEE Transactions on Network Science and Engineering*, vol. 10, no. 1, pp. 538-552, 2023. doi:10.1109/TNSE.2022.3217311 (arXiv:2110.01863)

[11] O. S. Egwuche, J. Greeff, A. E. Ezugwu, "Optimized Task Offloading in Multi-Domain IoT Networks Using Distributed Deep Reinforcement Learning in Edge Computing Environments," *IEEE Access*, vol. 13, pp. 26193-26207, 2025. doi:10.1109/ACCESS.2025.3535870

[12] P. Auer, N. Cesa-Bianchi, P. Fischer, "Finite-time Analysis of the Multiarmed Bandit Problem," *Machine Learning*, vol. 47, no. 2-3, pp. 235-256, 2002. doi:10.1023/A:1013689704352

[13] A. Garivier, E. Moulines, "On Upper-Confidence Bound Policies for Switching Bandit Problems," in *Algorithmic Learning Theory (ALT 2011)*, LNCS vol. 6925, Springer, 2011, pp. 174-188. doi:10.1007/978-3-642-24412-4_16 (earlier extended preprint: "On Upper-Confidence Bound Policies for Non-Stationary Bandit Problems," arXiv:0805.3415, 2008)

[14] P. Mach, Z. Becvar, "Mobile Edge Computing: A Survey on Architecture and Computation Offloading," *IEEE Communications Surveys & Tutorials*, vol. 19, no. 3, pp. 1628-1656, 2017. doi:10.1109/COMST.2017.2682318

[15] C. Sonmez, A. Ozgovde, C. Ersoy, "Fuzzy Workload Orchestration for Edge Computing," *IEEE Transactions on Network and Service Management*, vol. 16, no. 2, pp. 769-782, 2019. doi:10.1109/TNSM.2019.2901346

[16] Y. Sun, S. Zhou, J. Xu, "EMM: Energy-Aware Mobility Management for Mobile Edge Computing in Ultra Dense Networks," *IEEE Journal on Selected Areas in Communications*, vol. 35, no. 11, pp. 2637-2646, 2017. doi:10.1109/JSAC.2017.2760160 (arXiv:1709.02582)

[17] X. Wang, J. Ye, J. C. S. Lui, "Decentralized Task Offloading in Edge Computing: A Multi-User Multi-Armed Bandit Approach," in *Proc. IEEE INFOCOM*, 2022, pp. 1199-1208. doi:10.1109/INFOCOM48880.2022.9796961 (arXiv:2112.11818)

**Checked, but left out:**
- Sun et al., ICC 2018: the conference version of [4].
- Li et al., WWW 2010 (LinUCB): ours is not a contextual bandit (§4.3).
- Ouyang et al., INFOCOM 2019: about service placement, not task offloading.
- The Journal of Cloud Computing 2021 table in CONFIG.md §7: seen in a search snippet only.
