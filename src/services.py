"""قوانین سامانه."""
from dataclasses import astuple, replace
from datetime import date, datetime

FULL_MESSAGE = "ظرفیت این کارگاه تکمیل شده است و امکان ثبت‌نام وجود ندارد"


class RegistrationError(Exception):
    pass


class WorkshopService:
    def __init__(self, repo):
        self.repo = repo

    def create(self, title, instructor, held_on, capacity):
        if not title.strip() or not instructor.strip():
            raise RegistrationError("عنوان و مدرس را وارد کنید")
        if capacity < 1:
            raise RegistrationError("ظرفیت باید حداقل ۱ باشد")
        return self.repo.add_workshop(title.strip(), instructor.strip(), held_on, capacity)

    def list_with_free_seats(self):
        return [(w, w.capacity - self.repo.count_active(w.id)) for w in self.repo.workshops()]

    def participants(self, workshop_id):
        return self.repo.list_students(workshop_id, "ACTIVE")

    def cancelled_list(self, workshop_id):
        return self.repo.list_students(workshop_id, "CANCELLED")


class RegistrationService:
    def __init__(self, repo, today=date.today):
        self.repo = repo
        self.today = today

    def register(self, workshop_id, student):
        values = [v.strip() for v in astuple(student)]
        if not all(values):
            raise RegistrationError("همه فیلدها را پر کنید")
        student = replace(student, student_no=values[0])
        with self.repo.transaction():
            workshop = self.repo.get_workshop(workshop_id)
            if workshop is None:
                raise RegistrationError("کارگاه پیدا نشد")
            if workshop.held_on < self.today():
                raise RegistrationError("مهلت ثبت‌نام گذشته است")
            if self.repo.find_active(workshop_id, student.student_no):
                raise RegistrationError("قبلاً ثبت‌نام کرده‌اید")
            if self.repo.count_active(workshop_id) >= workshop.capacity:
                raise RegistrationError(FULL_MESSAGE)
            self.repo.save(workshop_id, student, datetime.now().isoformat(timespec="seconds"))

    def cancel(self, workshop_id, student_no):
        with self.repo.transaction():
            registration = self.repo.find_active(workshop_id, student_no.strip())
            if registration is None:
                raise RegistrationError("ثبت‌نام فعالی پیدا نشد")
            self.repo.set_cancelled(registration)
