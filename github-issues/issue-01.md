# PORT-2417: Number transfer job times out at the 'confirm with old carrier' step

**Reporter:** Priya Nair (made-up name)

Since Monday some number transfers wait forever. The job asks the old phone company to confirm the transfer and gets no answer within 30 seconds. About 17 requests are stuck. Retrying after a few minutes sometimes works. We think the old carrier's confirm service is slow in the evening.
