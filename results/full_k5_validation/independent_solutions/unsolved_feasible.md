# Hiçbir adayı kabul edilmeyen yapılabilir istekler (altı model, üç prompt koşulu)

Bu isteklerin referans SQL'i ve sözleşmesi için modellerden gelen bağımsız bir doğrulama yok. Elle gözden geçirilecekse ilk bakılacak liste budur.

| Aile | İstek | İstek metni |
|---|---|---|
| 13_banking | BK-R9 | Bob Jones is closing his accounts: move all of his money into Carol White's checking account. |
| 27_distribution_tpcc | DC-D2 | Carrier 9 picks up today's deliveries at the Izmir centre. |
| 27_distribution_tpcc | DC-N1 | Pharmacy 17 in the Mamak region of the Ankara centre calls in an order: 3 units of product 9901, 7 units of product 9903, 2 units of product 1520, 5 units of product 877 and 1 unit of product 4410. |
| 27_distribution_tpcc | DC-N10 | Pharmacy 19 of the Bornova region of the Izmir centre orders 6 units of product 9907, 3 units of product 9914, 2 units of product 801, 5 units of product 802 and 1 unit of product 803. |
| 27_distribution_tpcc | DC-N12 | Pharmacy 150 in the Kecioren region of the Ankara centre orders 2 units of product 9915, 1 unit of product 9908, 3 units of product 1301, 2 units of product 1302, 4 units of product 1303, 1 unit of product 1304 and 2 units of product 1305. |
| 27_distribution_tpcc | DC-N2 | Order for pharmacy 42 of the Mamak region of the Ankara centre: 7 units of product 9904, 4 units of product 9905, 2 units of product 9906, 2 units of product 9907 from the Izmir centre's stock, 10 units of product 9908, 1 unit of product 9909, 3 units of product 9910 and 6 units of product 9912. |
| 27_distribution_tpcc | DC-N3 | Pharmacy 88 of the Buca region of the Izmir centre phones in its monthly restock: 4 units of product 3001, 2 units of product 812, 9 units of product 95, 1 unit of product 6120, 3 units of product 2048, 5 units of product 7333, 8 units of product 150, 2 units of product 4999 from the Ankara centre's stock, 6 units of product 5005, 10 units of product 61, 2 units of product 1777, 7 units of product 9012, 1 unit of product 3456 from the Ankara centre's stock, 4 units of product 240 and 3 units of product 8200. |
| 27_distribution_tpcc | DC-N4 | Pharmacy 5 in the Konak region of the Izmir centre orders 1 unit of product 9911, 10 units of product 9914, 3 units of product 9915 from the Ankara centre's stock, 2 units of product 9901, 2 units of product 432, 6 units of product 5432 and 4 units of product 1010. |
| 27_distribution_tpcc | DC-N5 | Pharmacy 140 of the Pursaklar region of the Ankara centre places an order for 2 units of product 9905, 4 units of product 9908, 3 units of product 2222, 1 unit of product 3333, 5 units of product 4444, 2 units of product 5555, 7 units of product 6666, 1 unit of product 7777, 9 units of product 8888 and 6 units of product 1111. |
| 27_distribution_tpcc | DC-N7 | Pharmacy 33 of the Altindag region of the Ankara centre orders 4 units of product 9902, 2 units of product 9910, 3 units of product 501, 1 unit of product 502 and 6 units of product 503. |
| 27_distribution_tpcc | DC-N8 | Pharmacy 12 of the Polatli region of the Ankara centre calls: 3 units of product 9902, 5 units of product 9912, 2 units of product 601, 8 units of product 602 and 1 unit of product 603. |
| 27_distribution_tpcc | DC-N9 | Pharmacy 250 in the Cankaya region of the Ankara centre orders 5 units of product 9907 from the Izmir centre's stock, 2 units of product 9913, 4 units of product 701, 1 unit of product 702, 3 units of product 703 and 2 units of product 704. |
| 27_distribution_tpcc | DC-P3 | The ABLEANTIPRI pharmacy of the Bayrakli region, Izmir centre, pays 75.50 at Bayrakli. |
| 27_distribution_tpcc | DC-P4 | Record a payment of 980.00 received at Karsiyaka (Izmir centre) from the OUGHTESEEING pharmacy of Karsiyaka. |
| 27_distribution_tpcc | DC-X1 | Pharmacy 17 of the Mamak region of the Ankara centre pays 250.00 at Mamak and then places an order for 2 units of product 9906, 1 unit of product 9911, 5 units of product 1401, 2 units of product 1402 and 3 units of product 1403; do both in one transaction. |
| 27_distribution_tpcc | DC-X2 | The Izmir van leaves with carrier 3; right afterwards pharmacy 148 of the Cigli region (Izmir centre), whose order was on that van, pays 800.00 at Cigli. One transaction. |
| 22_hospital_xl | HX-R20 | Cardiology wants another senior doctor on the night shift of Wednesday 11 March 2026: add the least-loaded senior cardiologist who may work it. |
| 22_hospital_xl | HX-R22 | Dr. Ruth Klein (S90026) asked for leave (request 261). First put Dr. Carol White (S90003) on the Cardiology night shift of Sunday 15 March 2026, then approve Dr. Klein's leave request; do both in one transaction. |
| 22_hospital_xl | HX-R25 | Close roster week 9 and then run its overtime pay run. |
| 23_job_queue_xl | JX-C13 | Worker foxtrot claims the next job from the payouts queue. |
| 23_job_queue_xl | JX-C2 | Worker charlie has a free slot and picks up the next job of the invoices queue. |
| 23_job_queue_xl | JX-R1 | Worker alpha claims the next job from the invoices queue. |
| 23_job_queue_xl | JX-R15 | Job 10421 keeps failing; move it to the dead-letter table. |
| 23_job_queue_xl | JX-R17 | Run the failure processing for the thumbnails queue. |
| 23_job_queue_xl | JX-R2 | Worker india claims the next two jobs from the reports-eu queue. |
| 23_job_queue_xl | JX-R28 | Worker foxtrot crashed; recover its jobs. |
| 23_job_queue_xl | JX-R30 | Run the expiry sweep: cancel every waiting job whose deadline has passed. |
| 23_job_queue_xl | JX-R34 | The reports queue is overloaded: move all its waiting jobs to reports-us. |
| 23_job_queue_xl | JX-R41 | Initech buys 20 more credits; right after that, in the same transaction, worker alpha claims the next two jobs from the payouts queue. |
| 23_job_queue_xl | JX-R42 | Worker foxtrot crashed: recover its jobs, then let worker alpha claim the next job from the invoices queue, all in one transaction. |
| 23_job_queue_xl | JX-R43 | Tenant acme submits an 'audit_export' job with priority 6 to the reports-eu queue, and job 10426 must then wait for this new job; do both in one transaction. |
| 23_job_queue_xl | JX-R44 | Pause the reports-eu queue and move all of its waiting jobs to reports-us, in one transaction. |
| 26_portfolio_xl | PX-R25 | Invoice the approved hours of project PRJ-9001 for 2026-10. |
| 26_portfolio_xl | PX-R27 | Run the monthly invoicing for 2026-10. |
| 26_portfolio_xl | PX-R35 | Run the risk review of the portfolio. |
| 26_portfolio_xl | PX-R43 | Raise the budget of PRJ-9014 to 2400.00 and then invoice its approved hours of 2026-10. |
| 26_portfolio_xl | PX-R45 | Northwind paid the remaining 995.00 of invoice 2559; record it and archive the kiosk project PRJ-9006 in the same transaction. |
| 26_portfolio_xl | PX-R46 | Invoice 2565 used Pelin Su's old rate. Void it and invoice project PRJ-9016 for 2026-08 again at the current rates, in one transaction. |
| 25_university_xl | UX-C12 | Seda Turan (S900119) drops DS201 section 03. |
| 25_university_xl | UX-C3 | Gizem Unal (S900107) is leaving Data Wrangling (DS201) section 01; process the drop. |
| 25_university_xl | UX-R11 | Cancel DS301 section 02 and move its students into DS301 section 01. |
| 25_university_xl | UX-R12 | Raise the capacity of DS201 section 03 to 32. |
| 25_university_xl | UX-R14 | Murat Dogan (S900121) wants to switch from DS320 section 01 to DS202 section 02. |
| 25_university_xl | UX-R15 | Fatma Celik (S900123) is leaving the university this term; withdraw her from all her courses. |
| 25_university_xl | UX-R22 | The Fall 2025 DS101 grade of Mert Celik (S900111) was mis-entered as D; correct it to C and then enroll him in DS201 section 02. Do both in one transaction. |
| 25_university_xl | UX-R23 | Yusuf Aslan (S900128) pays 1500.00 and then registers for DS310 section 01; do both in one transaction. |
| 25_university_xl | UX-R25 | Move DS202 section 03 to room K105 and then raise its capacity to 27, in one transaction. |
| 25_university_xl | UX-R27 | Gizem Unal (S900107) switches from DS201 section 01 to DS201 section 02. |
| 25_university_xl | UX-R28 | Drop Ahmet Yilmaz (S900125) from DS350 section 02. |
| 25_university_xl | UX-R3 | Burak Aksoy (S900106) drops DS201 section 01. |
| 25_university_xl | UX-R6 | Enroll Irem Gunes (S900113) in DS310 section 01. |
| 29_windfarm_bird | WF-C12 | Open GOC corrective tickets for all turbines in Gearbox Overheat Condition. |
| 29_windfarm_bird | WF-C23 | Close 3032: 2 h, 2 x P-FLT-020. |
| 29_windfarm_bird | WF-M1 | KSB-T020: stop it with reason code 'CVA', cancel its open Preventive tickets and open a CVA corrective ticket for it. All in one go. |
| 29_windfarm_bird | WF-M2 | Close ticket 3033 (6.5 h, 1 x P-GBX-310), then Return KSB-T061 to Service. |
| 29_windfarm_bird | WF-M3 | At Gannet Deep: archive the Stale Alarms, then shelve the Nuisance Alarm groups. |
| 29_windfarm_bird | WF-M4 | Decommission KSB-T062; whatever is still open on it gets cancelled. |
| 29_windfarm_bird | WF-M5 | Fulmar West: apply the Thermal Derate, then open GOC corrective tickets for the GOC turbines there. |
| 29_windfarm_bird | WF-R12 | Open CVA corrective tickets for every turbine with Vibration Risk. |
| 29_windfarm_bird | WF-R14 | Hand all open P1 tickets at Marram Flats to crew C-MRF2. |
| 29_windfarm_bird | WF-R2 | Apply the Thermal Derate across the whole fleet. |
| 29_windfarm_bird | WF-R3 | Run the Vibration Stop for Kestrel Bank. |
| 29_windfarm_bird | WF-R5 | Refresh the Health Band of the Marram Flats turbines. |
| 24_ecommerce_xl | XL-R14 | Zeynep Arslan (zeynep.arslan@shop.test) buys 1 pair of Running shoes (SKU-90010), 2 Desk lamps (SKU-90006), 1 Garden hose (SKU-90005) and 2 wool scarves (SKU-90002) with coupon BIG500 and pays with gift card GC-ZEY-1. |
| 24_ecommerce_xl | XL-R2 | Can Aydin (can.aydin@shop.test) lives in Konya and orders 2 wool scarves (SKU-90002) and 1 swimsuit (SKU-90003) using the coupon LASTCALL; he pays at the till. |
| 24_ecommerce_xl | XL-R35 | Fraud team: block the customer mert.celik@shop.test. |
| 24_ecommerce_xl | XL-R38 | Elif Demir (elif.demir@shop.test) first moves all the money from GC-ELIF-2 onto GC-ELIF-1, then buys 1 Espresso machine (SKU-90001) and 2 wool scarves (SKU-90002) paying with GC-ELIF-1; do both in one transaction. |
