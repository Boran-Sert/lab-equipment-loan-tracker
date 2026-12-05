"""Giriş, ekipman listeleme, ödünç alma ve iade senaryosunu yük altında çalıştırır."""

import random
import re

from locust import HttpUser, between, task

STUDENTS = ["mehmet", "zeynep", "can", "elif"]
BORROW_FORM = re.compile(r'action="/equipment/(\d+)/borrow"')
RETURN_FORM = re.compile(r'action="/loans/(\d+)/return"')


class StudentUser(HttpUser):
    """Ekipman ödünç alıp iade eden bir öğrenciyi taklit eder."""

    wait_time = between(1, 3)

    def on_start(self) -> None:
        """Rastgele bir örnek öğrenci hesabıyla giriş yapar."""
        email = f"{random.choice(STUDENTS)}@labequ.local"
        self.client.post("/login", data={"email": email, "password": "ogrenci123"})

    @task
    def borrow_and_return(self) -> None:
        """Ekipmanları listeler, müsait birini ödünç alır ve hemen iade eder."""
        equipment_ids = BORROW_FORM.findall(self.client.get("/equipment").text)
        if not equipment_ids:
            return
        response = self.client.post(
            f"/equipment/{random.choice(equipment_ids)}/borrow",
            data={"days": 7},
            name="/equipment/[id]/borrow",
        )
        loan_ids = RETURN_FORM.findall(response.text)
        if loan_ids:
            self.client.post(f"/loans/{loan_ids[0]}/return", name="/loans/[id]/return")
